# kiksen.netconf.port_facts

Read all ports and return them grouped by kind

Has one option (below). Always reads all kinds with one get-config.

Return values (set with set_fact):

port_facts_all (list of dict): every interface; fields are listed below.

port_facts_access (list of dict): entries of kind access.

port_facts_trunk (list of dict): entries of kind trunk.

port_facts_member (list of dict): entries of kind member (port-channel members).

port_facts_channel (list of dict): entries of kind channel (Port-channel interfaces).

port_facts_unconfigured (list of dict): entries of kind unconfigured (no switchport mode, no channel-group).

port_facts_channel_names (list of str): names of all port-channels, e.g. `Port-channel1`, `Port-channel2`, sorted by number.

Interfaces that are skipped: Vlan, Loopback, Tunnel, Null and BDI interfaces and sub-interfaces (name with a dot).

## Kinds and switchport mode

Three separate fields describe a port: `kind` (type and role), `switchport_mode` (how the VLANs run) and `mode` (the NetBox mode derived from it). The default VLAN 1 depends on `switchport_mode` only, never on `kind`.

`kind` is decided in this order:

| Order | Condition | kind |
| --- | --- | --- |
| 1 | Port-channel interface | `channel` |
| 2 | has a channel-group (even with access or trunk settings) | `member` |
| 3 | switchport mode trunk | `trunk` |
| 4 | switchport mode access | `access` |
| 5 | none of the above | `unconfigured` |

## Fields of every entry

All fields are always present. A field that does not apply is `null` (or `false` for the flags).

| Field | Type | Content |
| --- | --- | --- |
| `interface` | str | Full name, e.g. `GigabitEthernet1/0/6` or `Port-channel2`. |
| `kind` | str | Type and role of the port: `access` (physical access port), `trunk` (physical trunk port), `member` (physical channel member), `channel` (virtual Port-channel, its `switchport_mode` is access or trunk) or `unconfigured` (physical, no switchport mode). |
| `switchport_mode` | str | How the VLANs run on the port, independent of `kind`: `access`, `trunk`, `dynamic` (`switchport mode dynamic auto/desirable`) or `none` (nothing usable configured, so the device default dynamic auto applies; also dot1q-tunnel and private-vlan). Members and channels carry the mode of their own switchport configuration. |
| `mode` | str or null | `access` (access port), `tagged` (trunk with an allowed VLAN list, also an empty one), `tagged-all` (trunk that allows all VLANs), `null` (no switchport mode). Members and channels carry the mode of their own switchport configuration. |
| `description` | str or null | Interface description. |
| `enabled` | bool | `false` if the port is shut down. |
| `untagged_vlan` | int or null | Access VLAN of an access port, or native VLAN of a trunk (default `1` for every port with `switchport_mode` access or trunk, including port-channels and members, if no VLAN is configured). `null` for `dynamic` and `none`. |
| `voice_vlan` | int or null | Voice VLAN of an access port. |
| `tagged_vlans` | list of int or null | Allowed VLANs of a trunk, sorted. The native VLAN is part of the list, because on Cisco the allowed list is an allow-list that has to contain it. `null` for `tagged-all` and for ports without a trunk. `[]` means that no VLAN is allowed. Runs of at least 4 consecutive VLANs are in `tagged_vlan_ranges` instead, unless `port_facts_expand_vlans` is true. |
| `tagged_vlan_ranges` | list of str or null | Runs of at least 4 consecutive allowed VLANs as `'100-200'`. `[]` if there is none (and always with `port_facts_expand_vlans: true`). `null` for `tagged-all` and for ports without a trunk. |
| `vlan_has_range` | bool | `true` if `tagged_vlan_ranges` is not empty. |
| `cdp_enable` | bool | `true` if the XML leaf `cdp/enable` is `true`; `false` if it is `false` or missing. |
| `lldp_transmit` | bool | `true` if the XML leaf `lldp/transmit` is `true`; `false` if it is `false` or missing. |
| `lldp_receive` | bool | `true` if the XML leaf `lldp/receive` is `true`; `false` if it is `false` or missing. |
| `switchport_nonegotiate` | bool | `true` if `switchport nonegotiate` is set, otherwise `false`. |
| `vtp` | bool | `true` if the `vtp` leaf of the interface is `true` (the interface default, not shown in the CLI); `false` if it is `false` (`no vtp`) or missing. |
| `portfast` | bool | `true` if `spanning-tree portfast-v2` is `access` or `trunk`; `false` if portfast is off or set to another mode (`disable`, `edge`, `network`). The deprecated `portfast` container is not read. |
| `bpduguard_enable` | bool | `true` if `spanning-tree bpduguard enable` is set, `false` if it is disabled explicitly (`bpduguard disable`) or not configured. |
| `ip_dhcp_snooping_trust` | bool | `true` if `ip dhcp snooping trust` is set, otherwise `false`. |
| `channel_group` | int or null | Channel-group number of a member, `null` for every other port. |
| `channel_group_mode` | str or null | Channel-group mode of a member, e.g. `active`, `passive`, `on`. |
| `rep_segment` | int or null | REP segment ID of the port, `null` without REP. |
| `rep_edge` | bool | `true` if the port is a REP edge port. |
| `rep_no_neighbor` | bool | `true` if the REP edge port has no neighbor (`edge no-neighbor`). With `rep_edge` this is Flexlink+. |
| `rep_role` | str or null | `primary` or `preferred`, `null` without REP or role. On Flexlink+ `primary` is the active port and `preferred` the standby port. |
| `source_template` | str or null | Name of the source template (`source template NAME`), `null` without one. |

## Example entries

One entry per kind (from `xml_example/all_interfaces.xml`). Every real entry has all 25 fields. These examples leave out
fields that are `null` or `false` and not the point of the example, e.g. `cdp_enable`, `lldp_transmit`, `lldp_receive`, `switchport_nonegotiate`, `ip_dhcp_snooping_trust` and `bpduguard_enable`
(see the printer port below, where they are set):

```yaml
# kind: access          (access port with voice VLAN)
- interface: GigabitEthernet1/0/2
  kind: access
  switchport_mode: access
  mode: access
  description: Arbeitsplatz
  enabled: true
  untagged_vlan: 123
  voice_vlan: 500
  tagged_vlans: null
  tagged_vlan_ranges: null
  vlan_has_range: false

# kind: access          (CDP and LLDP switched off on the port: no cdp enable, no lldp transmit, no lldp receive)
- interface: GigabitEthernet1/0/4
  kind: access
  switchport_mode: access
  mode: access
  description: Drucker
  enabled: true
  untagged_vlan: 123
  voice_vlan: null
  cdp_enable: false
  lldp_transmit: false
  lldp_receive: false

# kind: trunk           (native VLAN 100, allowed 100, 200, 300 -> the native VLAN stays in tagged_vlans)
- interface: GigabitEthernet1/0/6
  kind: trunk
  switchport_mode: trunk
  mode: tagged
  untagged_vlan: 100
  tagged_vlans: [100, 200, 300]
  tagged_vlan_ranges: []
  vlan_has_range: false

# kind: trunk           (no allowed list -> all VLANs)
- interface: GigabitEthernet1/0/8
  kind: trunk
  switchport_mode: trunk
  mode: tagged-all
  tagged_vlans: null
  tagged_vlan_ranges: null

# kind: member          (trunk configuration plus channel-group, 100-200 is a range)
- interface: GigabitEthernet1/0/7
  kind: member
  switchport_mode: trunk
  mode: tagged
  untagged_vlan: 101
  tagged_vlans: [5, 204, 205]
  tagged_vlan_ranges: ['100-200']
  vlan_has_range: true
  channel_group: 2
  channel_group_mode: active

# kind: channel         (Port-channel interface, channel_group is null)
- interface: Port-channel2
  kind: channel
  switchport_mode: trunk
  mode: tagged
  tagged_vlans: [5, 204, 205]
  tagged_vlan_ranges: ['100-200']
  channel_group: null

# kind: unconfigured    (no switchport mode, no channel-group)
- interface: GigabitEthernet1/0/1
  kind: unconfigured
  switchport_mode: none
  mode: null
  untagged_vlan: null
  tagged_vlans: null
```

Use the grouped lists or filter `port_facts_all`. `tagged_vlans` can be `null` (tagged-all), so drop those first, e.g. all trunks
that carry VLAN 200:

```yaml
- ansible.builtin.debug:
    msg: "{{ item.interface }}"
  loop: "{{ port_facts_trunk | selectattr('tagged_vlans', 'truthy') | selectattr('tagged_vlans', 'contains', 200) | list }}"
  loop_control:
    label: "{{ item.interface }}"
```

## Parameters

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `port_facts_expand_vlans` | bool | no | `False` | List every tagged VLAN in tagged_vlans. Without it, runs of at least 4 consecutive VLANs are reported as ranges (e.g. 100-200) in tagged_vlan_ranges. |
| `port_facts_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

## Example

```yaml
- ansible.builtin.include_role:
    name: kiksen.netconf.port_facts
```

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.port_facts`).
