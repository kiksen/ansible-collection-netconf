# kiksen.netconf.system_acl

Replace one standard ACL per NETCONF

- Replaces the standard ACL with the given name completely. All other ACLs stay as they are.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `system_acl_name` | str | yes |  | Name of the standard ACL, e.g. mgmt. |
| `system_acl_rules` | list | yes |  | Rules of the ACL in the given order. |
| `system_acl_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

See `examples/system_acl.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.system_acl`).
