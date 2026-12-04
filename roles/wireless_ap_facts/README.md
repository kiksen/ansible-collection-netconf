# kiksen.netconf.wireless_ap_facts

Read one access point per NETCONF

Reads exactly one AP, never all of them (a controller can have thousands). Give exactly one way to find it.

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `wireless_ap_facts_find_mac` | str | one of four |  | MAC address of the AP (`aa:bb:cc:dd:ee:ff`, `aabb.ccdd.eeff` or `aa-bb-cc-dd-ee-ff`). |
| `wireless_ap_facts_find_name` | str | one of four |  | Name of the AP. |
| `wireless_ap_facts_find_serial` | str | one of four |  | Serial number of the AP. |
| `wireless_ap_facts_find_ethernet_mac` | str | one of four |  | Ethernet MAC address of the AP. |
| `wireless_ap_facts_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

A name, a serial number and an Ethernet MAC exist only for **joined** APs. An AP that is not joined is not an error:
`wireless_ap_facts_found` is `false`. With `find_mac` the static tag assignment is still read, because it is
configuration and exists for a MAC even if the AP never joined.

Return values (set with set_fact):

| Fact | Content |
| --- | --- |
| `wireless_ap_facts_found` | `true` if the AP is joined |
| `wireless_ap_facts_mac` | MAC as lower case with colons, `none` if a name or serial was not found |
| `wireless_ap_facts_name`, `_ip`, `_serial`, `_ethernet_mac`, `_admin_state`, `_operation_state` | data of the joined AP, `none` if not joined |
| `wireless_ap_facts_policy_tag`, `_site_tag`, `_rf_tag` | the tags the AP uses (resolved) |
| `wireless_ap_facts_tag_source`, `wireless_ap_facts_misconfigured` | where the tags come from, and if the AP is misconfigured |
| `wireless_ap_facts_ap_profile`, `_flex_profile` | AP join profile and flex profile of the site tag of the AP |
| `wireless_ap_facts_static_tags` | configured assignment (`policy_tag`, `site_tag`, `rf_tag`, `name`), `{}` if none |

Requirements: the Python packages `xmltodict` and `netaddr` on the controller and the collection `ansible.utils`
(filters `ansible.utils.from_xml` and `ansible.utils.macaddr`).

**Not tested against a real AP.** The joined-AP data (`capwap-data`, the serial number filter, `tag-info`) was written
from the YANG model `Cisco-IOS-XE-wireless-access-point-oper` only. The lookup by MAC without a joined AP and the
static tags were tested on a controller without APs. Check the first run with a real AP.

## Example

```yaml
- ansible.builtin.import_role:
    name: kiksen.netconf.wireless_ap_facts
  vars:
    wireless_ap_facts_find_serial: FJC2345A1BC

- ansible.builtin.assert:
    that: wireless_ap_facts_found
    fail_msg: The AP is not joined to the controller.
    quiet: true
```

See also `examples/wireless_ap_facts.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.wireless_ap_facts`).
