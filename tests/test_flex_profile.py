"""Tests for the template of the role wireless_flex_profile."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from lxml import etree
from lxml.etree import _Element as Element

_ROOT = Path(__file__).parent.parent
_TEMPLATES = _ROOT / "roles" / "wireless_flex_profile" / "templates"
_REFERENCE = Path(__file__).parent / "data" / "lab_flex.xml"
_NS = {"f": "http://cisco.com/ns/yang/Cisco-IOS-XE-wireless-flex-cfg"}

_BRANCH: dict[str, object] = {
    "name": "flex-branch",
    "state": "present",
    "description": "Branch offices",
    "arp_caching": None,
    "native_vlan_id": 10,
    "vlan_names": [
        {"name": "corp", "vlan_id": 20},
        {"name": "guest", "vlan_id": 30},
    ],
}


def _render(values: dict[str, object]) -> str:
    """Render the flex profile template with the given role values."""
    env = Environment(loader=FileSystemLoader(_TEMPLATES), autoescape=False)
    variables = {f"wireless_flex_profile_{k}": v for k, v in values.items()}
    return env.get_template("flex_profile.xml.j2").render(**variables)


def _entry(xml: str, name: str) -> Element | None:
    """Return the flex-policy-entry with the given policy name or None."""
    root = etree.fromstring(xml.encode())
    for entry in root.iterfind(".//f:flex-policy-entry", _NS):
        if entry.findtext("f:policy-name", namespaces=_NS) == name:
            return entry
    return None


def _shape(element: Element) -> tuple[str, str, list[object]]:
    """Return tag, stripped text and children of an element, ignoring attributes."""
    return (
        etree.QName(element).localname,
        (element.text or "").strip(),
        [_shape(child) for child in element],
    )


def test_template_matches_lab_reference() -> None:
    """The branch profile renders like the entry in tests/data/lab_flex.xml."""
    rendered = _entry(_render(_BRANCH), "flex-branch")
    reference = _entry(_REFERENCE.read_text(), "flex-branch")
    assert rendered is not None
    assert reference is not None
    assert _shape(rendered) == _shape(reference)


def test_absent_removes_only_this_profile() -> None:
    """With state absent only the policy name is written, with the remove operation."""
    xml = _render(_BRANCH | {"state": "absent"})
    entry = _entry(xml, "flex-branch")
    assert entry is not None
    assert entry.get("{urn:ietf:params:xml:ns:netconf:base:1.0}operation") == "remove"
    assert [etree.QName(child).localname for child in entry] == ["policy-name"]
    assert _entry(xml, "default-flex-profile") is None


def test_without_vlans_writes_no_vlan_elements() -> None:
    """Without native VLAN and VLAN names neither element is written."""
    xml = _render(_BRANCH | {"native_vlan_id": None, "vlan_names": []})
    assert "native-vlan-id" not in xml
    assert "if-name-vlan-ids" not in xml
