# kiksen.netconf.wireless_ap_config

Configure one access point per NETCONF (policy tag, site tag, RF tag and name)

- Writes the three tags and, if given, the name of one AP. All other APs stay as they are.
- The AP is given by MAC, or by name or serial number if it is joined. Give exactly one.
- The assignment is configuration and is stored for a MAC even if the AP is not joined. It applies when the AP joins.
- The controller accepts tag names that do not exist and the role does not check them. Check them in the play (example below).

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `wireless_ap_config_policy_tag` | str | yes |  | Policy tag. |
| `wireless_ap_config_site_tag` | str | yes |  | Site tag. |
| `wireless_ap_config_rf_tag` | str | yes |  | RF tag. |
| `wireless_ap_config_find_mac` | str | one of three |  | MAC of the AP (`aa:bb:cc:dd:ee:ff`, `aabb.ccdd.eeff` or `aa-bb-cc-dd-ee-ff`). |
| `wireless_ap_config_find_name` | str | one of three |  | Name of the AP, the AP must be joined. |
| `wireless_ap_config_find_serial` | str | one of three |  | Serial number of the AP, the AP must be joined. |
| `wireless_ap_config_ap_name` | str | no |  | New name of the AP (1 to 32 printable ASCII characters, no space). Without it the name is not written. |
| `wireless_ap_config_operation` | str | no | `merge` | `merge` writes only the given values (a name that is not given stays), `replace` makes the whole entry equal to the template (a name that is not given is removed). |
| `wireless_ap_config_require_joined` | bool | no | `false` | Fail if the AP is not joined, also when it is given by MAC. |
| `wireless_ap_config_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## What happens when the AP is not there

- **MAC given**: no error. The tags are stored and apply when the AP joins. A typo in the MAC creates an entry for an AP that does not
  exist, so use `wireless_ap_config_require_joined: true` if the AP must be connected already.
- **Name or serial number given**: these exist only for joined APs. If the AP is not found the role fails with
  `The AP … is not joined … Give the MAC address` and writes nothing.
- **A tag does not exist**: the controller accepts it silently and the AP ends up misconfigured. The role does not check this.
  Read the tags with `wireless_facts` in the play and assert them before the role runs (example below).

The AP is found with the `find_*` parameters. `wireless_ap_config_ap_name` is the new name that is written, not a way to find the AP.

The role uses `wireless_ap_facts` to find the AP. It does not read the tags of the controller, the play calls `wireless_facts`.

**Tested** on a controller without APs: writing by MAC, merge against replace, the name, and the failure for a missing AP.
**Not tested**: finding a joined AP by name or serial number (see `wireless_ap_facts`).

## Example

Check the tags in the play first, then configure the AP. `wireless_facts` reads the controller on every call, so call it once
(for many APs, call it once before the loop):

```yaml
- ansible.builtin.import_role:
    name: kiksen.netconf.wireless_facts

- name: Check that the tags exist
  ansible.builtin.assert:
    that: item.name in item.existing
    fail_msg: "The {{ item.kind }} {{ item.name }} does not exist on the controller."
    quiet: true
  loop:
    - kind: policy tag
      name: default-policy-tag
      existing: "{{ wireless_facts_policy_tags }}"
    - kind: site tag
      name: site-branch
      existing: "{{ wireless_facts_site_tags }}"
    - kind: RF tag
      name: rf-branch
      existing: "{{ wireless_facts_rf_tags }}"
  loop_control:
    label: "{{ item.kind }} {{ item.name }}"

- ansible.builtin.import_role:
    name: kiksen.netconf.wireless_ap_config
  vars:
    wireless_ap_config_find_mac: aa:bb:cc:dd:ee:01
    wireless_ap_config_policy_tag: default-policy-tag
    wireless_ap_config_site_tag: site-branch
    wireless_ap_config_rf_tag: rf-branch
    wireless_ap_config_ap_name: ap-lobby-01
```

See also `examples/wireless_ap_config.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.wireless_ap_config`).
