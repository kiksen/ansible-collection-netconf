# kiksen.netconf.wireless_rf_tag

Replace or remove one wireless RF tag per NETCONF

- Replaces the RF tag with the given name completely. All other RF tags stay as they are.
- With `state: absent` only this RF tag is removed.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `wireless_rf_tag_name` | str | yes |  | Name of the RF tag. |
| `wireless_rf_tag_state` | str | no | present | `present` replaces, `absent` removes the RF tag. |
| `wireless_rf_tag_description` | str | no |  | Description. |
| `wireless_rf_tag_dot11a_rf_profile` | str | no |  | 5 GHz RF profile. |
| `wireless_rf_tag_dot11b_rf_profile` | str | no |  | 2.4 GHz RF profile. |
| `wireless_rf_tag_dot11_6ghz_rf_profile` | str | no |  | 6 GHz RF profile. |
| `wireless_rf_tag_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

See `examples/wireless_rf_tag.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.wireless_rf_tag`).
