# kiksen.netconf.system_snmp

Configure SNMPv3 only per NETCONF

- Writes one SNMPv3 group with a view, the given SNMPv3 users and the given trap hosts.
- Removes all SNMP v1/v2c communities, all other groups, users and trap hosts. Contact, location and the enabled trap types stay as they are.
- SNMPv3 users are not part of the running config on IOS-XE. They are written, but already existing users cannot always be found and removed.
- Passwords are written in plain text and localized by the device, so users may report changed on every run.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `system_snmp_group` | str | no | `GRP` | Name of the SNMPv3 group. |
| `system_snmp_view` | str | no | `V3VIEW` | Name of the read view of the group. |
| `system_snmp_view_mib` | str | no | `iso` | MIB subtree that is included in the view. |
| `system_snmp_acl` | str | no |  | Name of an ACL that limits the access of the group. Without a value no ACL is set. |
| `system_snmp_users` | list | yes |  | SNMPv3 users, all of them become members of the group. |
| `system_snmp_hosts` | list | no | `[]` | Trap hosts. Every other trap host is removed. |
| `system_snmp_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

See `examples/system_snmp.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.system_snmp`).
