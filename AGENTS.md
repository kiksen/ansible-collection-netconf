# AGENTS.md - Ansible NETCONF roles

## Toolchain
- Use **uv**: `uv sync`, `uv run ansible-playbook -i examples/inventory.yaml examples/<playbook>.yaml`. Never call a globally installed `ansible-playbook`; it lacks `ncclient`.
- Lint with `uv run ansible-lint`. Run `uv run ruff check` and `uv run pytest` for the Python filter plugins.

## Layout
- This repo is the Ansible collection `kiksen.netconf`. Roles are flat: `roles/<area>_<object>/`, e.g. `roles/port_access`. Reference them with the FQCN: `role: kiksen.netconf.port_access`.
- Playbooks and the lab inventory live in `examples/` and are not part of the built collection (`build_ignore` in `galaxy.yml`). NetBox roles live in the collection `kiksen.netbox` (own repo).
- Every role has `meta/main.yml`, `meta/argument_specs.yml`, `defaults/main.yml`, `tasks/main.yml` and a Jinja template in `templates/`.
- Example XML (output of `read_interface.yaml -e dump=<name>`) goes in `xml_example/`. Build templates from these files.
- Jinja filters live in `plugins/filter/`. Always use the FQCN in roles and playbooks (`| kiksen.netconf.vlan_list`); short names do not resolve.

## Variable naming
- **Every** variable defined by a role starts with the role name: `roles/port_access` -> `port_access_`.
  - Parameters: `port_access_interface`, `port_access_vlan`, `port_access_voice_vlan`, `port_access_description`.
  - Registered results: `port_access_<what>_result`, e.g. `port_access_edit_result`.
  - Variables set with `set_fact` or `{% set %}` in templates: `port_access_<what>`.
- After the prefix use a short, descriptive snake_case noun. Never use generic names like `result`, `data`, `vlan`, `tmp`.
- Optional parameters default to `null` in `defaults/main.yml`. Required parameters have no default and are marked `required: true` in `argument_specs.yml`.
- Playbooks pass role parameters under their prefixed names; do not rename them in playbooks.
- Task names are English; a Jinja expression may only appear at the end of a name (`name[template]`).
- **Every** task and handler has a `name`, also `debug`, `set_fact`, `assert`, `include_role` and `import_role` and tasks inside a `block`. Plays have a `name` too (ansible-lint `name[missing]`).
- A task that runs in a loop gets a fixed name without `item`. Ansible also templates the name of a skipped task, where `item` does not exist (warning `'item' is undefined`). Use `loop_control: label` to show the item.

## NETCONF conventions
- Use `ansible.netcommon.netconf_get` to read and `ansible.netcommon.netconf_config` to write.
- Use the `Cisco-IOS-XE-native` model. The `ietf-interfaces` model lacks VLAN, spanning-tree and storm-control.
- `netconf_config` content must have `<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">` as root.
- Use `merge`. To clear an optional setting, put `nc:operation="remove"` on that element instead of omitting it.
- Parse interface names with the `interface_part` filter (`type`, `switch`, `slot`, `subslot`, `port`, `id`). Do not split strings in templates.

## Workflow
- Before finishing: `uv run ansible-lint`, `uv run ruff check`, `uv run pytest` must pass.
- A re-run with unchanged values must report `changed=0` where the module allows it.
- Never commit credentials. The lab inventory uses test credentials only.

## YAML formatting
- Indent YAML in steps of 2 spaces only. Continuation lines of folded (`>-`) or literal scalars use the indent of the first line plus a multiple of 2; do not align them under an opening bracket. VS Code (indent-rainbow) marks odd indents red.
- Every line of a `.yml`/`.yaml` file must have an even number of leading spaces (2, 4, 6, ...). Continuation lines of a Jinja expression in a `>-` scalar are indented by the first line plus 2, never by 1 or 3 to line up under `{{`:
  ```yaml
  port_facts_channel_names: >-
    {{ port_facts_channel | map(attribute='interface')
      | map('regex_replace', '^Port-channel', '') | map('int') | sort }}
  ```
- Maximum line length in YAML files is 160 characters (ansible-lint `yaml[line-length]`). Wrap longer text: use a folded `>-` scalar and break the lines at a word boundary, with the continuation lines indented by an even number of spaces. A double-quoted string cannot be wrapped that way, so turn it into a `>-` scalar first.
- Check the line length before finishing: `git ls-files -co --exclude-standard -- '*.yml' '*.yaml' | grep -v '^yangmodels/' | xargs awk 'length($0)>160 {print FILENAME":"FNR}'` must print nothing.
- Check before finishing: `git ls-files -co --exclude-standard -- '*.yml' '*.yaml' | grep -v '^yangmodels/' | xargs awk 'match($0,/^ */){ if (RLENGTH%2==1 && $0 !~ /^ *$/) print FILENAME":"FNR }'` must print nothing.

## Test data
- Data that a test needs (XML replies of the lab, reference XML) lives in `tests/data/`, next to the tests, and is committed. Tests do not depend on `xml_example/` for new test data, because `xml_example/` is a scratch and template reference folder that can change.
- Replace passwords, secrets and pre-shared keys in the data by `REDACTED` before it is committed.

## Language
- Create all comments and documentation in english
- Reply in the same language the user is writing in, and follow them if they switch.

## Python test client
- This client is only for testing and exploring things manually. General changes are not done to python unless you are instructued to.

## Yang Models
- find all Cisco Yang Models in ./yanmodels as a reference. 