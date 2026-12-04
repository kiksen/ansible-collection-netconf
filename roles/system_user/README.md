# kiksen.netconf.system_user

Replace all local users per NETCONF

- Writes the given users with their password and removes every other local user (username entries).
- The user of the NETCONF connection (ansible_user) must be in the list, otherwise the role fails before it changes anything.
- Per user either a plain text password or a ready hash is given, never both.
- A plain text password is written as secret type 0 and hashed by the device. The device stores a salted hash, so every run reports changed.
- A hash is written as it is and keeps the run idempotent.

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `system_user_users` | list | yes |  | Users that remain on the device. |
| `system_user_users[].name` | str | yes |  | User name. |
| `system_user_users[].password` | str | no |  | Password in plain text. Keep it in an Ansible Vault. Mutually exclusive with secret. |
| `system_user_users[].secret` | str | no |  | Ready password hash as shown in the running config. Mutually exclusive with password. |
| `system_user_users[].secret_type` | int | no | `9` | Hash type of secret (5 = MD5, 8 = PBKDF2, 9 = scrypt). Only used together with secret. |
| `system_user_users[].privilege` | int | no | `15` | Privilege level of the user (0-15). |
| `system_user_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

See `examples/system_user.yaml`.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.system_user`).
