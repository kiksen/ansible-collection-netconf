# kiksen.netconf.wireless_site_tag

Replace or remove one wireless site tag per NETCONF

- Replaces the site tag with the given name completely. All other site tags stay as they are.
- With `state: absent` only this site tag is removed.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `wireless_site_tag_name` | str | yes |  | Name of the site tag. |
| `wireless_site_tag_state` | str | no | present | `present` replaces, `absent` removes the site tag. |
| `wireless_site_tag_description` | str | no |  | Description. |
| `wireless_site_tag_is_local_site` | bool | no | true | Local site or flex site. |
| `wireless_site_tag_flex_profile` | str | no |  | Flex profile, only used when `is_local_site` is false. |
| `wireless_site_tag_ap_join_profile` | str | no |  | AP join profile. |
| `wireless_site_tag_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

See `examples/wireless_site_tag.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.wireless_site_tag`).
