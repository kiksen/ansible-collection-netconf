# kiksen.netconf.system_hostname

Write the hostname of the device per NETCONF

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `system_hostname_name` | str | yes |  | New hostname of the device, e.g. sw-access-01. |
| `system_hostname_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

```yaml
- ansible.builtin.include_role:
    name: kiksen.netconf.system_hostname
  vars:
    system_hostname_name: <value>
```

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.system_hostname`).
