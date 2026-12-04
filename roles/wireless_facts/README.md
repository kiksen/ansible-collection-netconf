# kiksen.netconf.wireless_facts

Read the names of the wireless tags and profiles per NETCONF

The only parameter is the optional capability check.

| Name | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `wireless_facts_capabilities` | list | no | modules of the role | NETCONF modules checked against `capability_facts_modules` if the `capability_facts` role ran before. `[]` skips the check. |

Return values (set with set_fact), every value is a sorted list of names. The list is empty if nothing is configured.

| Fact | Content | YANG module |
| --- | --- | --- |
| `wireless_facts_flex_profiles` | flex profiles | Cisco-IOS-XE-wireless-flex-cfg |
| `wireless_facts_site_tags` | site tags | Cisco-IOS-XE-wireless-site-cfg |
| `wireless_facts_ap_profiles` | AP join profiles | Cisco-IOS-XE-wireless-site-cfg |
| `wireless_facts_rf_tags` | RF tags | Cisco-IOS-XE-wireless-rf-cfg |
| `wireless_facts_policy_tags` | policy tags | Cisco-IOS-XE-wireless-wlan-cfg |
| `wireless_facts_policy_profiles` | policy profiles | Cisco-IOS-XE-wireless-wlan-cfg |

Only the names are read, not the settings of the entries. The role is read only and changes nothing.

Every call reads the controller again. Call it once per play, and again after anything that creates or removes a profile.

Requirements: the Python package `xmltodict` on the controller and the collection `ansible.utils` (filter `ansible.utils.from_xml`).

## Example

```yaml
- ansible.builtin.import_role:
    name: kiksen.netconf.wireless_facts

- ansible.builtin.debug:
    var: wireless_facts_site_tags
```

See also `examples/wireless_facts.yaml`.

## Check that profiles exist before using them

Read the facts first, then assert. Use this before a role configures an AP, or before a role gets
the name of another profile as a parameter (e.g. a site tag that points to a flex profile).

One profile of each kind:

```yaml
- name: Read the wireless facts
  ansible.builtin.import_role:
    name: kiksen.netconf.wireless_facts

- name: Check that every profile of the AP exists
  ansible.builtin.assert:
    that:
      - ap_site_tag in wireless_facts_site_tags
      - ap_rf_tag in wireless_facts_rf_tags
      - ap_policy_tag in wireless_facts_policy_tags
      - ap_profile in wireless_facts_ap_profiles
    fail_msg: >-
      A profile of the AP is missing on the controller. Site tag {{ ap_site_tag }},
      RF tag {{ ap_rf_tag }}, policy tag {{ ap_policy_tag }}, AP profile {{ ap_profile }}.
    quiet: true
  vars:
    ap_site_tag: site-branch
    ap_rf_tag: rf-branch
    ap_policy_tag: default-policy-tag
    ap_profile: ap-branch
```

The assert above does not say which profile is missing. This variant checks one profile per loop item
and names the missing one in the error:

```yaml
- name: Check that every wanted profile exists
  ansible.builtin.assert:
    that: item.name in item.existing
    fail_msg: "The {{ item.kind }} {{ item.name }} does not exist on the controller."
    quiet: true
  loop:
    - kind: site tag
      name: site-branch
      existing: "{{ wireless_facts_site_tags }}"
    - kind: RF tag
      name: rf-branch
      existing: "{{ wireless_facts_rf_tags }}"
    - kind: policy tag
      name: default-policy-tag
      existing: "{{ wireless_facts_policy_tags }}"
    - kind: AP profile
      name: ap-branch
      existing: "{{ wireless_facts_ap_profiles }}"
    - kind: flex profile
      name: flex-branch
      existing: "{{ wireless_facts_flex_profiles }}"
    - kind: policy profile
      name: default-policy-profile
      existing: "{{ wireless_facts_policy_profiles }}"
  loop_control:
    label: "{{ item.kind }} {{ item.name }}"
```

The loop stops at the first missing profile. To collect all missing profiles in one message, compare
lists with the `difference` filter, e.g. `['rf-a', 'rf-b'] | difference(wireless_facts_rf_tags)`
returns the names that are not on the controller.

A profile that needs another profile, here a site tag with a flex profile. The role would fail on
the controller anyway, but this way the error is clear and nothing is written:

```yaml
- name: Read the wireless facts
  ansible.builtin.import_role:
    name: kiksen.netconf.wireless_facts

- name: Check that the flex profile for the site tag exists
  ansible.builtin.assert:
    that: "'flex-branch' in wireless_facts_flex_profiles"
    fail_msg: The flex profile flex-branch does not exist. Create it first with kiksen.netconf.wireless_flex_profile.
    quiet: true

- name: Create the site tag
  ansible.builtin.import_role:
    name: kiksen.netconf.wireless_site_tag
  vars:
    wireless_site_tag_name: site-branch
    wireless_site_tag_is_local_site: false
    wireless_site_tag_flex_profile: flex-branch
```

The facts are read once. If a play creates a profile and uses it afterwards, run the role again
after creating it, because the facts do not change by themselves.

The full specification is in `meta/argument_specs.yml` (`ansible-doc -t role kiksen.netconf.wireless_facts`).
