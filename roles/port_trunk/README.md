# kiksen.netconf.port_trunk

Write a physical port as trunk per NETCONF

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `port_trunk_interface` | str | yes |  | Interface-Name, z.B. GigabitEthernet1/0/6. |
| `port_trunk_description` | str | yes |  | Interface description. |
| `port_trunk_allowed_vlans` | raw | yes |  | Allowed VLANs: the string all (NetBox tagged-all), a list (e.g. [100, 200, 300]), a range string (e.g. 2-4094 or 1,20-30) or a mixed list (e.g. [1, "20-30", 100]). Valid range 1-4094. |
| `port_trunk_native_vlan` | int | no | `1` | Native VLAN (NetBox untagged), 1 or another VLAN ID. There is no trunk without a native VLAN; VLAN 1 is the default and is not written to the device. |
| `port_trunk_no_cdp_enable` | bool | no | `None` | Disable CDP on the port (cdp enable = false). With false or without a value the setting is removed. |
| `port_trunk_no_lldp_transmit` | bool | no | `None` | Disable LLDP transmit (no lldp transmit). With false or without a value the setting is removed. |
| `port_trunk_no_lldp_receive` | bool | no | `None` | Disable LLDP receive (no lldp receive). With false or without a value the setting is removed. |
| `port_trunk_flexlink_plus` | bool | no | `None` | Write the REP segment. Everything is derived from the interface: segment ID = port number (1/0/5 -> 5); switch 1 = edge no-neighbor primary (active Flexlink+ port), switch 2 = edge no-neighbor preferred (standby); other switch numbers are an error. With false or without a value REP is removed. |
| `port_trunk_nonegotiate` | bool | no | `False` | Configure 'switchport nonegotiate' on the port. The default false does not write it (not configured). |
| `port_trunk_dhcp_snooping_trust` | bool | no | `True` | Configure 'ip dhcp snooping trust' on the port (the default for trunks). With false it is not written. |
| `port_trunk_bpduguard_enable` | bool | no | `False` | Configure 'spanning-tree bpduguard enable' on the port. The default false does not write it. |
| `port_trunk_portfast` | bool | no | `False` | Configure spanning-tree portfast on the port. It is written as portfast-v2 trunk. The default false does not write it. |
| `port_trunk_vtp` | bool | no | `False` | Value of the vtp element on the interface: true is the interface default (`vtp`, not shown in the CLI), false is the visible `no vtp`. The default false writes `no vtp`. |
| `port_trunk_service_policy_out` | str | no | `QUEUE-OUT` | Name of the policy-map applied as output service-policy. |
| `port_trunk_enabled` | bool | no | `True` | Administrative state of the interface; false writes shutdown, true removes it. |
| `port_trunk_source_template` | str | no | `None` | Name of the source template (source template NAME), e.g. SERVER. Without a value (null, the default) none is written. |
| `port_trunk_storm_rising` | float | no | `10.0` | Storm-control rising threshold in percent, used for broadcast and multicast. |
| `port_trunk_storm_falling` | float | no | `0.0` | Storm-control falling threshold in percent, used for broadcast and multicast. |
| `port_trunk_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

```yaml
- ansible.builtin.include_role:
    name: kiksen.netconf.port_trunk
  vars:
    port_trunk_interface: <value>
    port_trunk_description: <value>
    port_trunk_allowed_vlans: <value>
```

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.port_trunk`).
