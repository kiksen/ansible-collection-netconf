"""Tests for the enabled flag in the interface templates."""

from pathlib import Path

import pytest
import yaml
from ansible.module_utils.common.arg_spec import ArgumentSpecValidator
from interface import interface_part, rep_segment
from jinja2 import Environment, FileSystemLoader

_ROLES = Path(__file__).parent.parent / "roles"

# role directory, template, variable prefix, extra variables needed to render
_CASES = [
    (
        "access",
        "access_port.xml.j2",
        "port_access",
        {"interface": "Gi1/0/5", "vlan": 10, "description": "pc", "voice_vlan": None},
    ),
    (
        "trunk",
        "trunk_port.xml.j2",
        "port_trunk",
        {"interface": "Gi1/0/5", "description": "up", "allowed_vlans": [10]},
    ),
    (
        "channel",
        "port_channel.xml.j2",
        "port_channel",
        {"interface": "Po1", "description": "lag", "allowed_vlans": [10]},
    ),
    (
        "channel_member",
        "channel_member.xml.j2",
        "port_channel_member",
        {"interface": "Gi1/0/5", "number": 1, "mode": "active"},
    ),
]


def _render(
    role: str, template: str, prefix: str, extra: dict[str, object], enabled: bool
) -> str:
    """Render a role template with the given enabled value."""
    env = Environment(
        loader=FileSystemLoader(_ROLES / f"port_{role}" / "templates"), autoescape=False
    )
    env.filters["kiksen.netconf.interface_part"] = interface_part
    env.filters["kiksen.netconf.rep_segment"] = rep_segment
    env.filters["kiksen.netconf.vlan_list"] = lambda vlans: ",".join(
        str(v) for v in vlans
    )
    defaults = {
        "native_vlan": 1,
        "mode": "trunk",
        "access_vlan": None,
        "voice_vlan": None,
        "description": None,
        "no_cdp_enable": None,
        "no_lldp_transmit": None,
        "no_lldp_receive": None,
        "flexlink_plus": None,
        "nonegotiate": None,
        "dhcp_snooping_trust": None,
        "service_policy_out": "QUEUE-OUT",
    }
    variables = {f"{prefix}_{k}": v for k, v in (defaults | extra).items()}
    variables[f"{prefix}_enabled"] = enabled
    return env.get_template(template).render(**variables)


@pytest.mark.parametrize(("role", "template", "prefix", "extra"), _CASES)
def test_disabled_writes_shutdown(
    role: str, template: str, prefix: str, extra: dict[str, object]
) -> None:
    """A disabled interface gets <shutdown/>."""
    xml = _render(role, template, prefix, extra, enabled=False)
    assert "<shutdown/>" in xml
    assert 'nc:operation="remove"' not in xml.split("<shutdown")[1].split(">")[0]


@pytest.mark.parametrize(("role", "template", "prefix", "extra"), _CASES)
def test_enabled_has_no_shutdown(
    role: str, template: str, prefix: str, extra: dict[str, object]
) -> None:
    """An enabled interface never carries a plain <shutdown/>."""
    xml = _render(role, template, prefix, extra, enabled=True)
    assert "<shutdown/>" not in xml


def test_shutdown_role_template() -> None:
    """The shutdown role writes only the name and <shutdown/>."""
    xml = _render(
        "shutdown",
        "shutdown.xml.j2",
        "port_shutdown",
        {"interface": "Gi1/1/1"},
        enabled=False,
    )
    assert "<shutdown/>" in xml
    assert "<name>1/1/1</name>" in xml
    assert "description" not in xml


def test_channel_access_mode_has_no_trunk_or_snooping() -> None:
    """An access port-channel writes the access VLAN, no trunk block and no DHCP trust."""
    xml = _render(
        "channel",
        "port_channel.xml.j2",
        "port_channel",
        {"interface": "Po30", "mode": "access", "access_vlan": 123},
        enabled=True,
    )
    assert "<access/>" in xml
    assert "<vlan>123</vlan>" in xml
    assert "<trunk" not in xml
    assert "snooping" not in xml
    assert "<storm-control>" in xml


def test_channel_trunk_mode_keeps_trunk_and_snooping() -> None:
    """The default mode still writes the trunk block and DHCP snooping trust."""
    xml = _render(
        "channel",
        "port_channel.xml.j2",
        "port_channel",
        {"interface": "Po2", "allowed_vlans": [10], "native_vlan": 101},
        enabled=True,
    )
    assert "<trunk/>" in xml
    assert "<vlan-id>101</vlan-id>" in xml
    assert "snooping" in xml


def _render_vlans(vlans: list[dict[str, object]], operation: str = "replace") -> str:
    """Render the VLAN template for the given VLAN list and operation."""
    env = Environment(
        loader=FileSystemLoader(_ROLES / "system_vlan" / "templates"),
        autoescape=False,
    )
    return env.get_template("vlan.xml.j2").render(
        system_vlan_list=vlans, system_vlan_operation=operation
    )


def test_vlan_template_replaces_container_and_skips_vlan_1() -> None:
    """The VLAN container is replaced, sorted by ID, and VLAN 1 is not written."""
    xml = _render_vlans(
        [{"vid": 200, "name": "Servers"}, {"vid": 1, "name": "default"}, {"vid": 100}]
    )
    assert '<vlan nc:operation="replace">' in xml
    assert "<id>1</id>" not in xml
    assert xml.index("<id>100</id>") < xml.index("<id>200</id>")
    assert "<name>Servers</name>" in xml
    assert xml.count("<name>") == 1


def test_vlan_template_merge_has_no_replace() -> None:
    """The merge operation leaves out the replace operation on the VLAN container."""
    xml = _render_vlans([{"vid": 100, "name": "Clients"}], operation="merge")
    assert "nc:operation" not in xml
    assert "<id>100</id>" in xml


_ACCESS = {"interface": "Gi1/0/5", "vlan": 10, "description": "pc", "voice_vlan": None}
_TRUNK = {"interface": "Gi1/0/6", "description": "up", "allowed_vlans": [10]}


def _role_defaults(role: str) -> dict[str, object]:
    """Return the role defaults without the role prefix."""
    data = yaml.safe_load((_ROLES / role / "defaults" / "main.yml").read_text())
    return {key.removeprefix(f"{role}_"): value for key, value in data.items()}


def test_access_defaults_write_nonegotiate_but_no_trust() -> None:
    """Access ports default to switchport nonegotiate on and DHCP snooping trust off."""
    defaults = _role_defaults("port_access")
    assert defaults["nonegotiate"] is True
    assert defaults["dhcp_snooping_trust"] is False
    extra = {k: defaults[k] for k in ("nonegotiate", "dhcp_snooping_trust")}
    xml = _render("access", "access_port.xml.j2", "port_access", _ACCESS | extra, True)
    assert "<nonegotiate" in xml
    assert "snooping" not in xml


def test_access_overrides() -> None:
    """Access: nonegotiate false omits it, trust true writes it."""
    xml = _render(
        "access",
        "access_port.xml.j2",
        "port_access",
        _ACCESS | {"nonegotiate": False, "dhcp_snooping_trust": True},
        True,
    )
    assert "<nonegotiate" not in xml
    assert "<trust/>" in xml


def test_trunk_defaults_write_trust_but_no_nonegotiate() -> None:
    """Trunks default to DHCP snooping trust on, nonegotiate off and native VLAN 1."""
    defaults = _role_defaults("port_trunk")
    assert defaults["nonegotiate"] is False
    assert defaults["dhcp_snooping_trust"] is True
    assert defaults["native_vlan"] == 1
    extra = {
        k: defaults[k] for k in ("nonegotiate", "dhcp_snooping_trust", "native_vlan")
    }
    xml = _render("trunk", "trunk_port.xml.j2", "port_trunk", _TRUNK | extra, True)
    assert "<trust/>" in xml
    assert "<nonegotiate" not in xml
    assert "<native>" not in xml  # native VLAN 1 is the default and not written


def test_trunk_overrides() -> None:
    """Trunk: nonegotiate true writes it, trust false omits it, native VLAN is written."""
    xml = _render(
        "trunk",
        "trunk_port.xml.j2",
        "port_trunk",
        _TRUNK
        | {"nonegotiate": True, "dhcp_snooping_trust": False, "native_vlan": 100},
        True,
    )
    assert "<nonegotiate" in xml
    assert "snooping" not in xml
    assert "<vlan-id>100</vlan-id>" in xml


def test_access_without_service_policy_writes_none() -> None:
    """A null service policy is not written; a name is written as output policy."""
    assert _role_defaults("port_access")["service_policy_out"] is None
    off = _render(
        "access",
        "access_port.xml.j2",
        "port_access",
        _ACCESS | {"service_policy_out": None},
        True,
    )
    assert "service-policy" not in off
    on = _render(
        "access",
        "access_port.xml.j2",
        "port_access",
        _ACCESS | {"service_policy_out": "QUEUE-OUT"},
        True,
    )
    assert "<output>QUEUE-OUT</output>" in on


def _access_xml(**extra: object) -> str:
    """Render the access template with the role defaults plus extra values."""
    defaults = _role_defaults("port_access")
    keys = ("bpduguard_enable", "portfast", "vtp")
    values = {k: defaults[k] for k in keys} | extra
    return _render(
        "access", "access_port.xml.j2", "port_access", _ACCESS | values, True
    )


def _trunk_xml(**extra: object) -> str:
    """Render the trunk template with the role defaults plus extra values."""
    defaults = _role_defaults("port_trunk")
    keys = ("bpduguard_enable", "portfast", "vtp")
    values = {k: defaults[k] for k in keys} | extra
    return _render("trunk", "trunk_port.xml.j2", "port_trunk", _TRUNK | values, True)


def test_access_bpduguard_and_portfast_defaults() -> None:
    """Access ports default to bpduguard enable and portfast-v2 access."""
    defaults = _role_defaults("port_access")
    assert defaults["bpduguard_enable"] is True
    assert defaults["portfast"] is True
    xml = _access_xml()
    assert "<bpduguard>" in xml
    assert "<portfast-v2>\n            <access/>" in xml
    assert "<portfast/>" not in xml  # the deprecated container is not written


def test_access_bpduguard_off_and_portfast_off() -> None:
    """Access: false drops bpduguard and false drops portfast."""
    xml = _access_xml(bpduguard_enable=False, portfast=False)
    assert "bpduguard" not in xml
    assert "portfast" not in xml


def test_trunk_spanning_tree_defaults_write_nothing() -> None:
    """Trunks default to no bpduguard and no portfast, so no spanning-tree block."""
    defaults = _role_defaults("port_trunk")
    assert defaults["bpduguard_enable"] is False
    assert defaults["portfast"] is False
    assert "spanning-tree" not in _trunk_xml()


def test_trunk_bpduguard_and_portfast() -> None:
    """Trunk: bpduguard and portfast trunk are written when switched on."""
    xml = _trunk_xml(bpduguard_enable=True, portfast=True)
    assert "<bpduguard>" in xml
    assert "<portfast-v2>\n            <trunk/>" in xml
    only_bpdu = _trunk_xml(bpduguard_enable=True)
    assert "<bpduguard>" in only_bpdu
    assert "portfast" not in only_bpdu


@pytest.mark.parametrize(
    ("role", "required"),
    [
        ("port_access", {"interface": "Gi1/0/5", "vlan": 1, "description": "x"}),
        (
            "port_trunk",
            {"interface": "Gi1/0/6", "description": "x", "allowed_vlans": "all"},
        ),
    ],
)
def test_portfast_bool_passes_argument_spec(
    role: str, required: dict[str, object]
) -> None:
    """The argument spec accepts true and false for portfast."""
    spec = yaml.safe_load((_ROLES / role / "meta" / "argument_specs.yml").read_text())
    options = spec["argument_specs"]["main"]["options"]
    validator = ArgumentSpecValidator(
        {
            k: {kk: vv for kk, vv in v.items() if kk != "description"}
            for k, v in options.items()
        }
    )
    base = {f"{role}_{k}": v for k, v in required.items()}
    for value in (True, False):
        result = validator.validate(base | {f"{role}_portfast": value})
        assert not result.error_messages, (value, result.error_messages)


def test_vtp_defaults_and_true() -> None:
    """The vtp element is written as false by default and as true when switched on."""
    for role, render in (("port_access", _access_xml), ("port_trunk", _trunk_xml)):
        assert _role_defaults(role)["vtp"] is False
        assert ">false</vtp>" in render(vtp=False)
        assert ">true</vtp>" in render(vtp=True)
