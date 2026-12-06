# kiksen.netconf.wireless_flex_profile

Replace or remove one wireless flex profile per NETCONF

- Replaces the flex profile with the given name completely. All other flex profiles stay as they are.
- With `state: absent` only this flex profile is removed.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `wireless_flex_profile_name` | str | yes |  | Name of the flex profile. |
| `wireless_flex_profile_state` | str | no | present | `present` replaces, `absent` removes the flex profile. |
| `wireless_flex_profile_description` | str | no |  | Description. |
| `wireless_flex_profile_native_vlan_id` | int | no |  | Native VLAN of the access points. |
| `wireless_flex_profile_arp_caching` | bool | no |  | ARP caching on the access point. |
| `wireless_flex_profile_vlan_names` | list | no | `[]` | VLANs (`name`, `vlan_id`, `acl_in`, `acl_out`). |
| `wireless_flex_profile_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

See `examples/wireless_flex_profile.yaml`. It writes the profile `flex-branch` (native VLAN 10, VLANs corp=20 and guest=30). The XML
the role produces for it matches the entry in `tests/data/lab_flex.xml` (checked by `tests/test_flex_profile.py`).

- `wireless_flex_profile_native_vlan_id` becomes `<native-vlan-id>`.
- `wireless_flex_profile_vlan_names` becomes `<if-name-vlan-ids>`: every item is one VLAN name mapped to a VLAN ID, optionally with ingress and egress ACL.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.wireless_flex_profile`).
