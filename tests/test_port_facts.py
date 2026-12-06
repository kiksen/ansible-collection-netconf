"""Tests for the filter port_facts."""

from pathlib import Path

import pytest
from ansible.errors import AnsibleFilterError
from port_facts import expand_vlans, port_facts, split_ranges

_EXAMPLE = Path(__file__).parent.parent / "xml_example" / "all_interfaces.xml"


@pytest.fixture(scope="module")
def ports() -> dict[str, dict[str, object]]:
    """Return the parsed lab reply keyed by interface name."""
    facts = port_facts(_EXAMPLE.read_text())
    return {str(port["interface"]): port for port in facts}


def _wrap(trunk_body: str) -> str:
    """Build a minimal reply with one trunk port around the given trunk body."""
    return f"""
    <data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><interface>
        <GigabitEthernet><name>1/0/9</name><switchport-config><switchport>
          <mode xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-switch"><trunk/></mode>
          <trunk xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-switch">{trunk_body}</trunk>
        </switchport></switchport-config></GigabitEthernet>
      </interface></native>
    </data>"""


def test_access_port_with_voice_vlan(ports: dict[str, dict[str, object]]) -> None:
    """An access port reports untagged and voice VLAN."""
    port = ports["GigabitEthernet1/0/2"]
    assert port["kind"] == "access"
    assert port["mode"] == "access"
    assert port["description"] == "Arbeitsplatz"
    assert port["untagged_vlan"] == 123
    assert port["voice_vlan"] == 500
    assert port["tagged_vlans"] is None


def test_access_port_without_voice_vlan_is_none(
    ports: dict[str, dict[str, object]],
) -> None:
    """A missing voice VLAN is reported as None."""
    assert ports["GigabitEthernet1/0/3"]["voice_vlan"] is None


def test_cdp_lldp_flags(ports: dict[str, dict[str, object]]) -> None:
    """CDP and LLDP are false for a false leaf and for a missing leaf."""
    assert ports["GigabitEthernet1/0/4"]["cdp_enable"] is False  # leaf false
    assert ports["GigabitEthernet1/0/4"]["lldp_transmit"] is False
    assert ports["GigabitEthernet1/0/4"]["lldp_receive"] is False
    assert ports["GigabitEthernet1/0/2"]["cdp_enable"] is False  # leaf missing
    assert ports["GigabitEthernet1/0/2"]["lldp_transmit"] is False
    assert ports["GigabitEthernet1/0/2"]["lldp_receive"] is False


def test_cdp_lldp_true_leaves() -> None:
    """CDP and LLDP are true only when the XML leaves are true."""
    xml = """
    <data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><interface>
        <GigabitEthernet><name>1/0/9</name>
          <cdp xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-cdp">
            <enable>true</enable></cdp>
          <lldp xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-lldp">
            <transmit>true</transmit><receive>false</receive></lldp>
        </GigabitEthernet>
      </interface></native>
    </data>"""
    port = port_facts(xml)[0]
    assert port["cdp_enable"] is True
    assert port["lldp_transmit"] is True
    assert port["lldp_receive"] is False


def test_trunk_native_vlan_stays_in_tagged(ports: dict[str, dict[str, object]]) -> None:
    """The native VLAN is untagged and stays in the tagged (allow) list."""
    port = ports["GigabitEthernet1/0/6"]
    assert port["kind"] == "trunk"
    assert port["mode"] == "tagged"
    assert port["untagged_vlan"] == 100
    assert port["tagged_vlans"] == [100, 200, 300]


def test_trunk_without_allowed_is_tagged_all(
    ports: dict[str, dict[str, object]],
) -> None:
    """A trunk without allowed list permits all VLANs."""
    port = ports["GigabitEthernet1/0/8"]
    assert port["kind"] == "trunk"
    assert port["mode"] == "tagged-all"
    assert port["tagged_vlans"] is None
    assert port["untagged_vlan"] == 1


def test_member_reports_channel_group(ports: dict[str, dict[str, object]]) -> None:
    """A port with channel-group is a member even if it holds trunk config."""
    port = ports["GigabitEthernet1/0/7"]
    assert port["kind"] == "member"
    assert port["channel_group"] == 2
    assert port["channel_group_mode"] == "active"
    assert port["mode"] == "tagged"
    assert port["vlan_has_range"] is True


def test_port_channels(ports: dict[str, dict[str, object]]) -> None:
    """Port-channels are kind channel; mode is inferred without explicit mode."""
    assert ports["Port-channel2"]["kind"] == "channel"
    assert ports["Port-channel2"]["tagged_vlans"] == [5, 204, 205]
    assert ports["Port-channel2"]["tagged_vlan_ranges"] == ["100-200"]
    assert ports["Port-channel2"]["vlan_has_range"] is True
    assert ports["Port-channel30"]["mode"] == "access"
    assert ports["Port-channel30"]["untagged_vlan"] == 123
    assert ports["Port-channel7"]["mode"] is None


def test_unconfigured_and_skipped(ports: dict[str, dict[str, object]]) -> None:
    """Ports without config are unconfigured; Vlan interfaces are skipped."""
    assert ports["GigabitEthernet1/0/1"]["kind"] == "unconfigured"
    assert ports["GigabitEthernet1/0/1"]["mode"] is None
    assert not any(name.startswith("Vlan") for name in ports)


def test_kinds_filter() -> None:
    """The kinds argument limits the result."""
    result = port_facts(_EXAMPLE.read_text(), ["member", "channel"])
    assert {port["kind"] for port in result} == {"member", "channel"}


@pytest.mark.parametrize(
    ("body", "mode", "tagged"),
    [
        (
            "<allowed><vlan-v2><vlan-choices><all/></vlan-choices></vlan-v2></allowed>",
            "tagged-all",
            None,
        ),
        (
            "<allowed><vlan-v2><vlan-choices><none/></vlan-choices></vlan-v2></allowed>",
            "tagged",
            [],
        ),
        (
            "<allowed><vlan-v2><vlan-choices><vlans>10-11</vlans><add>20</add></vlan-choices></vlan-v2></allowed>",
            "tagged",
            [10, 11, 20],
        ),
    ],
)
def test_allowed_choices(body: str, mode: str, tagged: list[int] | None) -> None:
    """The allowed VLAN choices map to mode and tagged list."""
    [port] = port_facts(_wrap(body))
    assert port["mode"] == mode
    assert port["tagged_vlans"] == tagged


def test_expand_vlans_rejects_out_of_range() -> None:
    """VLAN IDs outside 1-4094 are rejected."""
    with pytest.raises(ValueError, match="Invalid VLAN range"):
        expand_vlans("4095")


def test_invalid_xml_raises_filter_error() -> None:
    """Broken XML becomes an AnsibleFilterError."""
    with pytest.raises(AnsibleFilterError):
        port_facts("<data")


def test_expand_lists_every_vlan() -> None:
    """With expand=True all VLANs are listed and no range is reported."""
    result = {
        str(port["interface"]): port
        for port in port_facts(_EXAMPLE.read_text(), expand=True)
    }
    port = result["Port-channel2"]
    assert port["tagged_vlans"] == [5, *range(100, 201), 204, 205]
    assert port["tagged_vlan_ranges"] == []
    assert port["vlan_has_range"] is False


@pytest.mark.parametrize(
    ("vlans", "singles", "ranges"),
    [
        ([], [], []),
        ([10, 11, 12], [10, 11, 12], []),
        ([10, 11, 12, 13], [], ["10-13"]),
        ([5, 10, 11, 12, 13, 20], [5, 20], ["10-13"]),
        ([1, 2, 3, 4, 6, 7, 8, 9, 10], [], ["1-4", "6-10"]),
    ],
)
def test_split_ranges(vlans: list[int], singles: list[int], ranges: list[str]) -> None:
    """Only runs of at least four consecutive VLANs become a range."""
    assert split_ranges(vlans) == (singles, ranges)


def test_access_and_tagged_all_have_no_ranges(
    ports: dict[str, dict[str, object]],
) -> None:
    """Ports without a tagged list report no ranges."""
    for name in ("GigabitEthernet1/0/2", "GigabitEthernet1/0/8"):
        assert ports[name]["tagged_vlan_ranges"] is None
        assert ports[name]["vlan_has_range"] is False


def test_enabled_flag_follows_shutdown_element() -> None:
    """A port is disabled only when it carries a shutdown element."""
    xml = _wrap("")
    assert port_facts(xml)[0]["enabled"] is True
    shut = xml.replace("<name>1/0/9</name>", "<name>1/0/9</name><shutdown/>")
    assert port_facts(shut)[0]["enabled"] is False


_NEG = "http://cisco.com/ns/yang/Cisco-IOS-XE-switch"


def _single(mode: str, extra: str) -> dict[str, object]:
    """Parse one inline port of the given mode with extra interface children."""
    xml = f"""
    <data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><interface>
        <GigabitEthernet><name>1/0/9</name>{extra}</GigabitEthernet>
      </interface></native>
    </data>"""
    xml = xml.replace(
        "<name>1/0/9</name>",
        f'<name>1/0/9</name><switchport-config><switchport><mode xmlns="{_NEG}">'
        f"<{mode}/></mode></switchport></switchport-config>",
    )
    return port_facts(xml)[0]


def test_nonegotiate_and_trust_from_lab(
    ports: dict[str, dict[str, object]],
) -> None:
    """switchport_nonegotiate and ip_dhcp_snooping_trust mirror the XML leaves."""
    assert ports["GigabitEthernet1/0/2"]["switchport_nonegotiate"] is False
    assert ports["GigabitEthernet1/0/4"]["switchport_nonegotiate"] is True
    assert ports["GigabitEthernet1/0/8"]["switchport_nonegotiate"] is True
    assert ports["GigabitEthernet1/0/6"]["switchport_nonegotiate"] is False
    assert ports["GigabitEthernet1/0/2"]["ip_dhcp_snooping_trust"] is False
    assert ports["GigabitEthernet1/0/6"]["ip_dhcp_snooping_trust"] is True
    assert ports["GigabitEthernet1/0/7"]["ip_dhcp_snooping_trust"] is True
    assert ports["Port-channel2"]["ip_dhcp_snooping_trust"] is True


def test_switchport_mode_from_lab(ports: dict[str, dict[str, object]]) -> None:
    """switchport_mode is independent of kind and also set for channels and members."""
    expected = {
        "GigabitEthernet1/0/1": "none",
        "GigabitEthernet1/0/2": "access",
        "GigabitEthernet1/0/6": "trunk",
        "GigabitEthernet1/0/7": "trunk",
        "Port-channel2": "trunk",
        "Port-channel30": "access",
        "Port-channel7": "none",
    }
    for name, mode in expected.items():
        assert ports[name]["switchport_mode"] == mode, name


def test_trust_without_leaf_is_false() -> None:
    """A port without the trust leaf reports false, in any mode."""
    for mode in ("trunk", "access"):
        assert _single(mode, "")["ip_dhcp_snooping_trust"] is False


def test_trust_leaf_is_true_in_any_mode() -> None:
    """The trust leaf gives true for access and trunk alike."""
    trust = (
        '<ip><dhcp><snooping xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-dhcp">'
        "<trust/></snooping></dhcp></ip>"
    )
    for mode in ("trunk", "access"):
        assert _single(mode, trust)["ip_dhcp_snooping_trust"] is True


def test_trunk_without_native_vlan_defaults_to_one() -> None:
    """A trunk without a native VLAN reports untagged_vlan 1, not null."""
    port = _single("trunk", "")
    assert port["kind"] == "trunk"
    assert port["untagged_vlan"] == 1


def test_port_channel_without_native_vlan_defaults_to_one() -> None:
    """A port-channel in trunk mode without a native VLAN reports untagged_vlan 1."""
    xml = f"""
    <data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><interface>
        <Port-channel><name>9</name><switchport-config><switchport>
          <mode xmlns="{_NEG}"><trunk/></mode>
        </switchport></switchport-config></Port-channel>
      </interface></native>
    </data>"""
    port = port_facts(xml)[0]
    assert port["kind"] == "channel"
    assert port["untagged_vlan"] == 1


def test_port_channel_access_with_trust() -> None:
    """A port-channel in access mode with trust sets the access flags."""
    xml = f"""
    <data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><interface>
        <Port-channel><name>9</name><switchport-config><switchport>
          <mode xmlns="{_NEG}"><access/></mode>
        </switchport></switchport-config>
        <ip><dhcp><snooping xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-dhcp">
          <trust/></snooping></dhcp></ip></Port-channel>
      </interface></native>
    </data>"""
    port = port_facts(xml)[0]
    assert port["kind"] == "channel"
    assert port["switchport_mode"] == "access"
    assert port["ip_dhcp_snooping_trust"] is True
    assert port["switchport_nonegotiate"] is False
    assert port["untagged_vlan"] == 1


def test_dynamic_mode() -> None:
    """An explicit dynamic mode has no VLAN facts and no flags."""
    xml = f"""
    <data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
      <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><interface>
        <GigabitEthernet><name>1/0/9</name><switchport-config><switchport>
          <mode xmlns="{_NEG}"><dynamic>auto</dynamic></mode>
        </switchport></switchport-config></GigabitEthernet>
      </interface></native>
    </data>"""
    port = port_facts(xml)[0]
    assert port["switchport_mode"] == "dynamic"
    assert port["kind"] == "unconfigured"
    assert port["mode"] is None
    assert port["untagged_vlan"] is None
    assert port["switchport_nonegotiate"] is False


def test_access_without_vlan_defaults_to_one() -> None:
    """An access port without an access VLAN reports untagged_vlan 1."""
    port = _single("access", "")
    assert port["untagged_vlan"] == 1


def test_other_dhcp_snooping_config_is_not_trust() -> None:
    """Other ip dhcp snooping settings (e.g. limit rate) do not count as trust."""
    limit = (
        '<ip><dhcp><snooping xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-dhcp">'
        "<limit><rate>123</rate></limit></snooping></dhcp></ip>"
    )
    for mode in ("trunk", "access"):
        assert _single(mode, limit)["ip_dhcp_snooping_trust"] is False


def test_bpduguard_from_lab(ports: dict[str, dict[str, object]]) -> None:
    """bpduguard_enable is true for an enable element and false without it."""
    assert ports["GigabitEthernet1/0/2"]["bpduguard_enable"] is True
    assert ports["GigabitEthernet1/0/6"]["bpduguard_enable"] is False


def test_bpduguard_disable_is_false() -> None:
    """An explicit bpduguard disable is reported as false."""
    stp = (
        '<spanning-tree xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-spanning-tree">'
        "<bpduguard><disable/></bpduguard></spanning-tree>"
    )
    enable = stp.replace("<disable/>", "<enable/>")
    assert _single("access", stp)["bpduguard_enable"] is False
    assert _single("access", enable)["bpduguard_enable"] is True


def _portfast_xml(body: str) -> str:
    """Return a spanning-tree element with the given children."""
    return (
        '<spanning-tree xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-spanning-tree">'
        f"{body}</spanning-tree>"
    )


def test_portfast_from_portfast_v2() -> None:
    """portfast is true for portfast-v2 access or trunk and false otherwise."""
    cases = {
        "<portfast-v2><access/></portfast-v2>": True,
        "<portfast-v2><trunk/></portfast-v2>": True,
        "<portfast-v2><disable/></portfast-v2>": False,
        "<portfast-v2><edge><trunk/></edge></portfast-v2>": False,
        "<portfast-v2><network/></portfast-v2>": False,
        "<portfast><trunk/></portfast>": False,  # deprecated container is ignored
        "": False,
    }
    for body, expected in cases.items():
        assert _single("trunk", _portfast_xml(body))["portfast"] is expected, body


def test_vtp_from_lab_and_inline(ports: dict[str, dict[str, object]]) -> None:
    """vtp is true only for a vtp leaf with the text true."""
    assert ports["GigabitEthernet1/0/6"]["vtp"] is False  # leaf false
    assert ports["GigabitEthernet1/0/2"]["vtp"] is False  # leaf missing
    vtp = '<vtp xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-vtp">true</vtp>'
    assert _single("trunk", vtp)["vtp"] is True


_DATA = Path(__file__).parent / "data"


@pytest.mark.parametrize(
    ("name", "edge", "no_neighbor", "role"),
    [
        ("rep_no_neighbor_primary", True, True, "primary"),
        ("rep_no_neighbor_preferred", True, True, "preferred"),
        ("rep_primary", True, False, "primary"),
        ("rep_preferred", False, False, "preferred"),
    ],
)
def test_rep_facts(name: str, edge: bool, no_neighbor: bool, role: str) -> None:
    """REP segment, edge, no-neighbor and role are read from the rep container."""
    port = port_facts((_DATA / f"{name}.xml").read_text())[0]
    assert port["rep_segment"] == 5
    assert port["rep_edge"] is edge
    assert port["rep_no_neighbor"] is no_neighbor
    assert port["rep_role"] == role


def test_rep_absent(ports: dict[str, dict[str, object]]) -> None:
    """A port without a rep container has no REP facts."""
    port = ports["GigabitEthernet1/0/2"]
    assert port["rep_segment"] is None
    assert port["rep_edge"] is False
    assert port["rep_no_neighbor"] is False
    assert port["rep_role"] is None


def test_source_template() -> None:
    """source_template is the name below source/template/template-name."""
    port = port_facts((_DATA / "source_template.xml").read_text())[0]
    assert port["source_template"] == "SERVER"


def test_source_template_absent(ports: dict[str, dict[str, object]]) -> None:
    """A port without a source element has no source template."""
    assert ports["GigabitEthernet1/0/2"]["source_template"] is None
