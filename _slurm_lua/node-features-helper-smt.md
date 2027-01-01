---
layout: script
title: "node_features/helpers script: switch SMT on or off"
seo_title: "node_features/helpers script: switch SMT on or off"
description: "A helper for the node_features/helpers plugin that reports whether SMT is active and switches it when a job asks for the other setting with..."
summary: "A helper for the node_features/helpers plugin that reports whether SMT is active and switches it when a job asks for the other setting with --constraint=smt_on or smt_off."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: power-boot
category_title: "Power saving, reboot and node features"
kind_label: "Slurm node_features/helpers script in Lua"
code_language: lua
filename: "node-features-helper-smt.lua"
download: /assets/slurm-lua/node-features-helper-smt.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm node_features/helpers script lua node_features/helpers script: switch smt on or off", "slurm power saving, reboot and node features", "node features helper smt"]
related:
  - { slug: unkillablestepprogram-collect-evidence, title: "UnkillableStepProgram: capture why a step would not die" }
  - { slug: resumeprogram-ipmi-power-on, title: "ResumeProgram: power nodes on with IPMI" }
  - { slug: suspendprogram-ipmi-power-off, title: "SuspendProgram: power idle nodes off with IPMI" }
  - { slug: rebootprogram-safe-reboot, title: "RebootProgram: reboot a node cleanly" }
  - { slug: warn-no-launcher-in-multinode-script, title: "Warn when a multi-node script never calls srun" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is called by the node_features/helpers plugin to report or set active node features. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download node-features-helper-smt.lua](/assets/slurm-lua/node-features-helper-smt.lua){: .download-link} 42 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  node-features-helper-smt.lua
  node_features/helpers script: switch SMT on or off

  A helper for the node_features/helpers plugin that reports whether SMT is
  active and switches it when a job asks for the other setting with
  --constraint=smt_on or smt_off.

  Standalone Lua program for Slurm node_features/helpers script.
  It is called by the node_features/helpers plugin to report or set active node features.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/node-features-helper-smt/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Whole file as a string, or nil when it cannot be read.
local function read_file(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local data = fh:read("*a")
  fh:close()
  return data
end

local control = "/sys/devices/system/cpu/smt/control"
local wanted = arg[1]
if wanted == nil then
  local state = (read_file(control) or ""):gsub("%s+$", "")
  print(state == "on" and "smt_on" or "smt_off")
  os.exit(0)
end
local value = ({ smt_on = "on", smt_off = "off" })[wanted]
if value == nil then os.exit(1) end
local fh = io.open(control, "w")
if fh == nil then os.exit(1) end
fh:write(value, "\n")
fh:close()
os.exit(0)
```

## Install

1. Copy the script to every node, owned by root, mode 0755.
2. Set `NodeFeaturesPlugins=node_features/helpers` in slurm.conf.
3. Declare the features in `helpers.conf`:

```
NodeName=node[001-064] Feature=smt_on,smt_off Helper=/etc/slurm/node-features-helper-smt.lua
MutuallyExclusive=smt_on,smt_off
```

4. Restart slurmd on the nodes and slurmctld.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| /sys/devices/system/cpu/smt/control contains "on" | exit 0; prints "smt_on" |
| arguments: smt_off | exit 0; writes "off" to /sys/devices/system/cpu/smt/control |
| arguments: turbo | exit 1 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- helpers.conf decides whether a feature change also reboots the node. SMT can be switched at run time, so no reboot is needed for this one.
- slurmd must be restarted or reconfigured after the CPU count changes, or the node will be marked invalid.
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
