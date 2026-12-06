# kiksen.netconf.port_access

Write an access port per NETCONF

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `port_access_interface` | str | yes |  | Interface name, e.g. GigabitEthernet1/0/5 (Gi1/0/5 works too). |
| `port_access_vlan` | int | yes |  | Access VLAN. |
| `port_access_voice_vlan` | int | no | `None` | Voice VLAN. Without a value an existing voice VLAN is removed. |
| `port_access_description` | str | yes |  | Interface description. |
| `port_access_no_cdp_enable` | bool | no | `None` | Disable CDP on the port (cdp enable = false). With false or without a value the setting is removed. |
| `port_access_no_lldp_transmit` | bool | no | `None` | Disable LLDP transmit (no lldp transmit). With false or without a value the setting is removed. |
| `port_access_no_lldp_receive` | bool | no | `None` | Disable LLDP receive (no lldp receive). With false or without a value the setting is removed. |
| `port_access_nonegotiate` | bool | no | `True` | Configure 'switchport nonegotiate' on the port (the default for access ports). With false it is not written, i.e. 'no switchport nonegotiate'. |
| `port_access_dhcp_snooping_trust` | bool | no | `False` | Configure 'ip dhcp snooping trust' on the port. The default false (untrusted) does not write it. |
| `port_access_service_policy_out` | str | no | `None` | Name of the policy-map applied as output service-policy, e.g. QUEUE-OUT. Without a value (null, the default) no service-policy is written. |
| `port_access_bpduguard_enable` | bool | no | `True` | Configure 'spanning-tree bpduguard enable' on the port (the default for access ports). With false it is not written. |
| `port_access_portfast` | bool | no | `True` | Configure spanning-tree portfast on the port (the default for access ports). It is written as portfast-v2 access. With false it is not written. |
| `port_access_vtp` | bool | no | `False` | Value of the vtp element on the interface: true is the interface default (`vtp`, not shown in the CLI), false is the visible `no vtp`. The default false writes `no vtp`. |
| `port_access_enabled` | bool | no | `True` | Administrative state of the interface; false writes shutdown, true removes it. |
| `port_access_source_template` | str | no | `None` | Name of the source template (source template NAME), e.g. SERVER. Without a value (null, the default) none is written. |
| `port_access_storm_rising` | float | no | `10.0` | Storm-control rising threshold in percent, used for broadcast and multicast. |
| `port_access_storm_falling` | float | no | `0.0` | Storm-control falling threshold in percent, used for broadcast and multicast. |
| `port_access_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

```yaml
- ansible.builtin.include_role:
    name: kiksen.netconf.port_access
  vars:
    port_access_interface: <value>
    port_access_vlan: <value>
    port_access_description: <value>
```

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.port_access`).
