# kiksen.netconf.capability_facts

Read the NETCONF capabilities of the device and check the ones a role needs

- Without a parameter the role reads all capabilities of the device and stores them as facts.
- Every other role of this collection has a variable `<role>_capabilities` (e.g. `port_access_capabilities`) in its defaults and starts this role as a dependency.
- Then the role fails if a module is missing, but only when `capability_facts_modules` is set and not empty. Otherwise it does nothing.
- To skip the check for one role, set its `<role>_capabilities` to `[]`.
- The check is optional: run the role once without a parameter to switch it on.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `capability_facts_check` | bool | no | `false` | `true` starts the check run. Set by the roles. |
| `capability_facts_required` | list | no | `[]` | YANG module names the calling role needs. Set by the roles, not by the user. |
| `capability_facts_role` | str | no | unknown | Name of the calling role for the error message. Set by the roles. |

## Return values

| Name | Type | Description |
| --- | --- | --- |
| `capability_facts_uris` | list | All capability URIs of the hello message. |
| `capability_facts_modules` | list | All module names the device offers (capabilities and schema list merged), sorted. The check uses this list. |

## Example

See `examples/capability_facts.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.capability_facts`).
