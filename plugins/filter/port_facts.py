"""Jinja filter that turns a Cisco-IOS-XE-native interface reply into port facts."""

from dataclasses import asdict, dataclass
from enum import StrEnum

from ansible.errors import AnsibleFilterError
from lxml import etree
from lxml.etree import _Element as Element

VLAN_MIN = 1
VLAN_MAX = 4094
# Runs of at least this many consecutive VLANs are reported as a range.
MIN_RANGE = 4
# Access VLAN and native VLAN of a port in access or trunk mode when none is set.
DEFAULT_VLAN = 1

# Interface containers below native/interface that carry no switchport facts.
_SKIPPED_TYPES = frozenset({"Vlan", "Loopback", "Tunnel", "Null", "BDI"})


class Kind(StrEnum):
    """Role of a port, derived from its configuration."""

    ACCESS = "access"
    TRUNK = "trunk"
    MEMBER = "member"
    CHANNEL = "channel"
    UNCONFIGURED = "unconfigured"


class SwitchportMode(StrEnum):
    """How the VLANs run on a port (``switchport mode``), independent of ``kind``.

    ``none`` means nothing usable is configured (the device default applies,
    which is dynamic auto) or an unsupported mode such as dot1q-tunnel is set.
    """

    ACCESS = "access"
    TRUNK = "trunk"
    DYNAMIC = "dynamic"
    NONE = "none"


class RepRole(StrEnum):
    """Role of a REP port in its segment."""

    PRIMARY = "primary"
    PREFERRED = "preferred"


class Mode(StrEnum):
    """VLAN mode using the NetBox names."""

    ACCESS = "access"
    TAGGED = "tagged"
    TAGGED_ALL = "tagged-all"


@dataclass(frozen=True, slots=True)
class PortFacts:
    """Facts of a single interface."""

    interface: str
    kind: Kind
    switchport_mode: SwitchportMode
    mode: Mode | None
    description: str | None
    enabled: bool
    untagged_vlan: int | None
    voice_vlan: int | None
    tagged_vlans: list[int] | None
    tagged_vlan_ranges: list[str] | None
    vlan_has_range: bool
    # CDP and LLDP mirror the XML leaves cdp/enable, lldp/transmit and
    # lldp/receive. They are true only if the leaf is "true"; a missing leaf is false.
    cdp_enable: bool
    lldp_transmit: bool
    lldp_receive: bool
    # switchport_nonegotiate: true if the empty leaf switchport-config/switchport/
    #   nonegotiate is present ("switchport nonegotiate"), otherwise false.
    switchport_nonegotiate: bool
    # ip_dhcp_snooping_trust: true if the empty leaf ip/dhcp/snooping/trust is
    #   present ("ip dhcp snooping trust"), otherwise false.
    ip_dhcp_snooping_trust: bool
    # bpduguard_enable: true if spanning-tree/bpduguard/enable is present
    #   ("spanning-tree bpduguard enable"). An explicit bpduguard/disable or no
    #   bpduguard element at all gives false.
    bpduguard_enable: bool
    # portfast: true if spanning-tree/portfast-v2 has the leaf access or trunk,
    #   otherwise false (no portfast-v2, disable, edge, network). The deprecated
    #   spanning-tree/portfast container is not read.
    portfast: bool
    # vtp: true if the leaf vtp directly below the interface is "true" (the
    #   interface default "vtp", not shown in the CLI); false if it is "false"
    #   ("no vtp") or missing.
    vtp: bool
    channel_group: int | None
    channel_group_mode: str | None
    # REP (Cisco-IOS-XE-rep, rep/segment/id). Flexlink+ is rep_edge and
    # rep_no_neighbor together.
    # rep_segment: segment ID, null without REP.
    rep_segment: int | None
    # rep_edge: true if the leaf edge is present.
    rep_edge: bool
    # rep_no_neighbor: true if the leaf no-neighbor is present.
    rep_no_neighbor: bool
    # rep_role: "preferred" or "primary" or null. The device reports a preferred
    #   no-neighbor port with both leaves, so preferred wins over primary.
    rep_role: RepRole | None
    # source_template: name from source/template/template-name/template-name
    #   ("source template NAME"), null if the interface has none.
    source_template: str | None


def _local(element: Element) -> str:
    """Return the tag name of an element without its namespace."""
    return etree.QName(element).localname


def _text(parent: Element | None, path: str) -> str | None:
    """Return the stripped text of the element at ``path`` below ``parent``."""
    if parent is None:
        return None
    found = parent.find(path)
    if found is None or found.text is None:
        return None
    return found.text.strip()


def _int(parent: Element | None, path: str) -> int | None:
    """Return the integer value of the element at ``path`` or None."""
    value = _text(parent, path)
    return int(value) if value else None


def expand_vlans(value: str) -> list[int]:
    """Expand a VLAN string such as '5,100-102' into a sorted list of unique IDs."""
    vlans: set[int] = set()
    for token in value.replace(" ", "").split(","):
        if not token:
            continue
        low_text, sep, high_text = token.partition("-")
        low = int(low_text)
        high = int(high_text) if sep else low
        if not VLAN_MIN <= low <= high <= VLAN_MAX:
            raise ValueError(f"Invalid VLAN range {token!r}")
        vlans.update(range(low, high + 1))
    return sorted(vlans)


def split_ranges(vlans: list[int]) -> tuple[list[int], list[str]]:
    """Split sorted VLAN IDs into single VLANs and ranges like '102-200'.

    Only runs of at least ``MIN_RANGE`` consecutive VLANs become a range.
    """
    singles: list[int] = []
    ranges: list[str] = []
    run: list[int] = []
    for vlan in [*vlans, VLAN_MAX + 2]:  # sentinel flushes the last run
        if run and vlan != run[-1] + 1:
            if len(run) >= MIN_RANGE:
                ranges.append(f"{run[0]}-{run[-1]}")
            else:
                singles.extend(run)
            run = []
        run.append(vlan)
    return singles, ranges


def _allowed_vlans(trunk: Element | None) -> tuple[Mode, list[int] | None]:
    """Return the trunk VLAN mode and the tagged VLAN list of a trunk element.

    A trunk without an ``allowed`` node permits all VLANs (tagged-all). The
    choices ``vlans`` and ``add`` are merged, ``none`` yields an empty list and
    ``except`` yields every VLAN but the listed ones.
    """
    choices = (
        None if trunk is None else trunk.find("{*}allowed/{*}vlan-v2/{*}vlan-choices")
    )
    if choices is None:
        return Mode.TAGGED_ALL, None
    if choices.find("{*}all") is not None:
        return Mode.TAGGED_ALL, None
    if choices.find("{*}none") is not None:
        return Mode.TAGGED, []
    except_text = _text(choices, "{*}except")
    if except_text is not None:
        excluded = set(expand_vlans(except_text))
        return Mode.TAGGED, [
            v for v in range(VLAN_MIN, VLAN_MAX + 1) if v not in excluded
        ]
    listed = {
        vlan
        for tag in ("vlans", "add")
        for vlan in expand_vlans(_text(choices, f"{{*}}{tag}") or "")
    }
    return Mode.TAGGED, sorted(listed)


def _switchport_mode(switchport: Element | None) -> SwitchportMode:
    """Return the switchport mode, inferring a missing explicit mode.

    An explicit ``mode`` wins (trunk, access, dynamic). Without one, a bare
    trunk or access child decides. Everything else (nothing configured,
    dot1q-tunnel, private-vlan) is ``none``.
    """
    if switchport is None:
        return SwitchportMode.NONE
    explicit = switchport.find("{*}mode")
    if explicit is not None:
        if explicit.find("{*}trunk") is not None:
            return SwitchportMode.TRUNK
        if explicit.find("{*}access") is not None:
            return SwitchportMode.ACCESS
        if explicit.find("{*}dynamic") is not None:
            return SwitchportMode.DYNAMIC
    if switchport.find("{*}trunk") is not None:
        return SwitchportMode.TRUNK
    if switchport.find("{*}access") is not None:
        return SwitchportMode.ACCESS
    return SwitchportMode.NONE


def _rep_role(segment: Element | None) -> RepRole | None:
    """Return the REP role of a segment element; preferred wins over primary."""
    if segment is None:
        return None
    if segment.find(".//{*}preferred") is not None:
        return RepRole.PREFERRED
    if segment.find(".//{*}primary") is not None:
        return RepRole.PRIMARY
    return None


def _parse_interface(entry: Element, expand: bool) -> PortFacts:
    """Build the facts of one interface entry below native/interface.

    The tag of the entry is the interface type, e.g. ``GigabitEthernet``.
    """
    type_name = _local(entry)
    name = f"{type_name}{_text(entry, '{*}name')}"
    switchport = entry.find("{*}switchport-config/{*}switchport")
    sw_mode = _switchport_mode(switchport)

    mode: Mode | None = None
    untagged: int | None = None
    tagged: list[int] | None = None
    if sw_mode == SwitchportMode.ACCESS:
        mode = Mode.ACCESS
        untagged = _int(switchport, "{*}access/{*}vlan/{*}vlan")
    elif sw_mode == SwitchportMode.TRUNK:
        trunk = switchport.find("{*}trunk") if switchport is not None else None
        untagged = _int(trunk, "{*}native/{*}vlan/{*}vlan-id")
        mode, tagged = _allowed_vlans(trunk)

    group = entry.find("{*}channel-group")
    group_number = _int(group, "{*}number")
    if type_name == "Port-channel":
        kind = Kind.CHANNEL
    elif group_number is not None:
        kind = Kind.MEMBER
    elif sw_mode == SwitchportMode.TRUNK:
        kind = Kind.TRUNK
    elif sw_mode == SwitchportMode.ACCESS:
        kind = Kind.ACCESS
    else:
        kind = Kind.UNCONFIGURED

    # Every port in access or trunk mode (so also port-channels and members)
    # without an explicit access/native VLAN uses the default VLAN 1.
    if sw_mode in (SwitchportMode.ACCESS, SwitchportMode.TRUNK) and untagged is None:
        untagged = DEFAULT_VLAN
    # The native VLAN stays in tagged_vlans: on Cisco the allowed list is an
    # allow-list that has to contain the native VLAN as well.
    ranges: list[str] | None = None
    if tagged is not None:
        singles, ranges = ([*tagged], []) if expand else split_ranges(tagged)
        tagged = singles

    nonegotiate = (
        switchport is not None and switchport.find("{*}nonegotiate") is not None
    )
    portfast_v2 = entry.find("{*}spanning-tree/{*}portfast-v2")
    portfast = portfast_v2 is not None and (
        portfast_v2.find("{*}access") is not None
        or portfast_v2.find("{*}trunk") is not None
    )
    trust = entry.find("{*}ip/{*}dhcp/{*}snooping/{*}trust") is not None
    rep = entry.find("{*}rep/{*}segment/{*}id")

    return PortFacts(
        interface=name,
        kind=kind,
        switchport_mode=sw_mode,
        mode=mode,
        description=_text(entry, "{*}description"),
        enabled=entry.find("{*}shutdown") is None,
        untagged_vlan=untagged,
        voice_vlan=_int(switchport, "{*}voice/{*}vlan/{*}vlan"),
        tagged_vlans=tagged,
        tagged_vlan_ranges=ranges,
        vlan_has_range=bool(ranges),
        cdp_enable=_text(entry, "{*}cdp/{*}enable") == "true",
        lldp_transmit=_text(entry, "{*}lldp/{*}transmit") == "true",
        lldp_receive=_text(entry, "{*}lldp/{*}receive") == "true",
        switchport_nonegotiate=nonegotiate,
        ip_dhcp_snooping_trust=trust,
        portfast=portfast,
        vtp=_text(entry, "{*}vtp") == "true",
        bpduguard_enable=entry.find("{*}spanning-tree/{*}bpduguard/{*}enable")
        is not None,
        channel_group=group_number,
        channel_group_mode=_text(group, "{*}mode"),
        rep_segment=_int(rep, "{*}id"),
        rep_edge=rep is not None and rep.find("{*}edge") is not None,
        rep_no_neighbor=rep is not None and rep.find(".//{*}no-neighbor") is not None,
        rep_role=_rep_role(rep),
        source_template=_text(
            entry, "{*}source/{*}template/{*}template-name/{*}template-name"
        ),
    )


def parse_ports(xml: str, expand: bool = False) -> list[PortFacts]:
    """Parse a get/get-config reply containing native/interface into port facts."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    root = etree.fromstring(xml.encode(), parser)
    ports: list[PortFacts] = []
    for entry in root.iterfind(".//{*}native/{*}interface/*"):
        name = _text(entry, "{*}name")
        if _local(entry) in _SKIPPED_TYPES or name is None or "." in name:
            continue  # no switchport facts or sub-interface
        ports.append(_parse_interface(entry, expand))
    return ports


def port_facts(
    xml: str, kinds: list[str] | None = None, expand: bool = False
) -> list[dict[str, object]]:
    """Jinja filter: return the port facts of a native interface reply as dicts.

    ``kinds`` limits the result to the given kinds (access, trunk, member,
    channel, unconfigured). Runs of consecutive tagged VLANs are reported in
    ``tagged_vlan_ranges`` (e.g. '102-200'); with ``expand=True`` every VLAN is
    listed in ``tagged_vlans`` instead. Example: ``reply.stdout | port_facts(expand=true)``.
    """
    try:
        wanted = {Kind(kind) for kind in kinds} if kinds is not None else None
        ports = parse_ports(str(xml), expand)
    except (ValueError, etree.XMLSyntaxError) as err:
        raise AnsibleFilterError(f"port_facts: {err}") from err
    return [
        {
            key: str(value) if isinstance(value, StrEnum) else value
            for key, value in asdict(port).items()
        }
        for port in ports
        if wanted is None or port.kind in wanted
    ]


class FilterModule:
    """Register the filter with Ansible."""

    def filters(self) -> dict[str, object]:
        """Return the available filters."""
        return {"port_facts": port_facts}
