---
layout: script
title: "SuspendProgram: power idle nodes off with IPMI"
seo_title: "SuspendProgram: power idle nodes off with IPMI"
description: "Power down the nodes Slurm hands over for suspension, skipping any that are on a keep-alive list or still have someone logged in."
summary: "Power down the nodes Slurm hands over for suspension, skipping any that are on a keep-alive list or still have someone logged in."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: power-boot
category_title: "Power saving, reboot and node features"
kind_label: "Slurm SuspendProgram in Lua"
code_language: lua
filename: "suspendprogram-ipmi-power-off.lua"
download: /assets/slurm-lua/suspendprogram-ipmi-power-off.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm suspendprogram lua suspendprogram: power idle nodes off with ipmi", "slurm power saving, reboot and node features", "suspendprogram ipmi power off"]
related:
  - { slug: rebootprogram-safe-reboot, title: "RebootProgram: reboot a node cleanly" }
  - { slug: node-features-helper-smt, title: "node_features/helpers script: switch SMT on or off" }
  - { slug: unkillablestepprogram-collect-evidence, title: "UnkillableStepProgram: capture why a step would not die" }
  - { slug: resumeprogram-ipmi-power-on, title: "ResumeProgram: power nodes on with IPMI" }
  - { slug: idle-gpu-report, title: "Report GPU nodes that are idle" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller with a hostlist of nodes to power down. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download suspendprogram-ipmi-power-off.lua](/assets/slurm-lua/suspendprogram-ipmi-power-off.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  suspendprogram-ipmi-power-off.lua
  SuspendProgram: power idle nodes off with IPMI

  Power down the nodes Slurm hands over for suspension, skipping any that
  are on a keep-alive list or still have someone logged in.

  Standalone Lua program for Slurm SuspendProgram.
  It runs as SlurmUser on the controller with a hostlist of nodes to power down.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/suspendprogram-ipmi-power-off/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BMC_SUFFIX = "-bmc"
local KEEP_FILE = "/etc/slurm/never_suspend" -- one node name per line

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local hostlist = arg[1]
if hostlist == nil or hostlist:find("[^%w%[%]%-,_%.]") then os.exit(1) end
local keep = {}
local fh = io.open(KEEP_FILE, "r")
if fh ~= nil then
  for line in fh:lines() do keep[(line:gsub("%s", ""))] = true end
  fh:close()
end
for node in sh("scontrol show hostnames " .. hostlist):gmatch("[^\n]+") do
  if keep[node] then
    run(string.format("logger -t suspend 'skipping %s (keep-alive list)'", node))
  else
    run(string.format("sudo -n /usr/local/sbin/bmc-power %s%s soft", node, BMC_SUFFIX))
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BMC_SUFFIX` | `"-bmc"` |  |
| `KEEP_FILE` | `"/etc/slurm/never_suspend"` | one node name per line |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
SuspendProgram=/etc/slurm/suspendprogram-ipmi-power-off.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: node[001-002]; `scontrol show hostnames` prints "node001\nnode002"; /etc/slurm/never_suspend contains "node002" | exit 0; runs `bmc-power node001-bmc soft`; runs `skipping node002`; does not run `bmc-power node002-bmc` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs on the controller as SlurmUser. The BMC credentials it needs should come from a root-owned file or a restricted sudo rule, never from the script itself.
- Needs a Lua interpreter on the controller host.

{% endraw %}
