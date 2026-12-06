"""Tests for the template of the role wireless_site_tag."""

from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader
from lxml import etree
from lxml.etree import _Element as Element

_ROOT = Path(__file__).parent.parent
_TEMPLATES = _ROOT / "roles" / "wireless_site_tag" / "templates"
_REFERENCE = Path(__file__).parent / "data" / "lab_site.xml"
_NS = {"s": "http://cisco.com/ns/yang/Cisco-IOS-XE-wireless-site-cfg"}

_BASE: dict[str, object] = {
    "state": "present",
    "description": None,
    "is_local_site": True,
    "flex_profile": None,
    "ap_join_profile": None,
}


def _render(values: dict[str, object]) -> str:
    """Render the site tag template with the given role values."""
    env = Environment(loader=FileSystemLoader(_TEMPLATES), autoescape=False)
    variables = {f"wireless_site_tag_{k}": v for k, v in (_BASE | values).items()}
    return env.get_template("site_tag.xml.j2").render(**variables)


def _entry(xml: str, name: str) -> Element | None:
    """Return the site-tag-config with the given name or None."""
    root = etree.fromstring(xml.encode())
    for entry in root.iterfind(".//s:site-tag-config", _NS):
        if entry.findtext("s:site-tag-name", namespaces=_NS) == name:
            return entry
    return None


def _shape(element: Element) -> tuple[str, str, list[object]]:
    """Return tag, stripped text and children, ignoring attributes, order and empty leaves.

    The device adds empty leaves (e.g. fabric-control-plane-name) that the role
    does not write; they carry no setting and are dropped on both sides. The device
    also lists the leaves in another order than the template, which does not matter.
    """
    children = sorted(
        (
            _shape(child)
            for child in element
            if len(child) or (child.text or "").strip()
        ),
        key=lambda shape: (shape[0], shape[1]),
    )
    return etree.QName(element).localname, (element.text or "").strip(), children


@pytest.mark.parametrize(
    ("name", "values"),
    [
        (
            "site-branch",
            {
                "description": "Branch office",
                "is_local_site": False,
                "ap_join_profile": "ap-branch",
            },
        ),
        (
            "ST-Mannheim",
            {
                "description": "test",
                "is_local_site": False,
                "flex_profile": "flex-branch",
                "ap_join_profile": "ap-branch",
            },
        ),
        (
            "default-site-tag",
            {"description": "default site tag", "is_local_site": False},
        ),
    ],
)
def test_template_matches_lab_reference(name: str, values: dict[str, object]) -> None:
    """Each site tag renders like its entry in tests/data/lab_site.xml."""
    rendered = _entry(_render({"name": name} | values), name)
    reference = _entry(_REFERENCE.read_text(), name)
    assert rendered is not None
    assert reference is not None
    assert _shape(rendered) == _shape(reference)


def test_flex_profile_only_for_flex_site() -> None:
    """A local site never writes a flex profile (YANG when condition)."""
    xml = _render({"name": "x", "is_local_site": True, "flex_profile": "flex-branch"})
    assert "flex-profile" not in xml
    assert "<is-local-site>true</is-local-site>" in xml


def test_absent_removes_only_this_site_tag() -> None:
    """With state absent only the name is written, with the remove operation."""
    xml = _render({"name": "site-old", "state": "absent"})
    entry = _entry(xml, "site-old")
    assert entry is not None
    assert entry.get("{urn:ietf:params:xml:ns:netconf:base:1.0}operation") == "remove"
    assert [etree.QName(child).localname for child in entry] == ["site-tag-name"]
