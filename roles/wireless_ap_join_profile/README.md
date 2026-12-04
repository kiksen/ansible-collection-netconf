# kiksen.netconf.wireless_ap_join_profile

Replace or remove one wireless AP join profile per NETCONF

- Replaces the AP join profile with the given name completely. All other AP join profiles stay as they are.
- With `state: absent` only this AP join profile is removed.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `wireless_ap_join_profile_name` | str | yes |  | Name of the AP join profile. |
| `wireless_ap_join_profile_state` | str | no | present | `present` replaces, `absent` removes the AP join profile. |
| `wireless_ap_join_profile_description` | str | no |  | Description. |
| `wireless_ap_join_profile_led_state` | bool | no |  | LED of the access points on or off. |
| `wireless_ap_join_profile_country_code` | str | no |  | Two letter country code, e.g. `de`. |
| `wireless_ap_join_profile_username` | str | no |  | Management user of the APs (needs password and secret). |
| `wireless_ap_join_profile_password` | str | no |  | Login password of the user (no_log). |
| `wireless_ap_join_profile_password_type` | str | no | clear | `clear` or `aes`. |
| `wireless_ap_join_profile_secret` | str | no |  | Enable secret of the user (no_log). |
| `wireless_ap_join_profile_secret_type` | str | no | clear | `clear` or `aes`. |
| `wireless_ap_join_profile_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

See `examples/wireless_ap_join_profile.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.wireless_ap_join_profile`).
