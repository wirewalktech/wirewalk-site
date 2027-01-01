---
layout: script
title: "ResumeProgram: power nodes on with IPMI"
seo_title: "ResumeProgram: power nodes on with IPMI"
description: "Expand the hostlist Slurm passes in and power each node on through its BMC. The basic ResumeProgram for on-premises power saving."
summary: "Expand the hostlist Slurm passes in and power each node on through its BMC. The basic ResumeProgram for on-premises power saving."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: power-boot
category_title: "Power saving, reboot and node features"
kind_label: "Slurm ResumeProgram in Lua"
code_language: lua
filename: "resumeprogram-ipmi-power-on.lua"
download: /assets/slurm-lua/resumeprogram-ipmi-power-on.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm resumeprogram lua resumeprogram: power nodes on with ipmi", "slurm power saving, reboot and node features", "resumeprogram ipmi power on"]
related:
  - { slug: suspendprogram-ipmi-power-off, title: "SuspendProgram: power idle nodes off with IPMI" }
  - { slug: rebootprogram-safe-reboot, title: "RebootProgram: reboot a node cleanly" }
  - { slug: node-features-helper-smt, title: "node_features/helpers script: switch SMT on or off" }
  - { slug: unkillablestepprogram-collect-evidence, title: "UnkillableStepProgram: capture why a step would not die" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller with a hostlist of nodes to power up. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download resumeprogram-ipmi-power-on.lua](/assets/slurm-lua/resumeprogram-ipmi-power-on.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  resumeprogram-ipmi-power-on.lua
  ResumeProgram: power nodes on with IPMI

  Expand the hostlist Slurm passes in and power each node on through its
  BMC. The basic ResumeProgram for on-premises power saving.

  Standalone Lua program for Slurm ResumeProgram.
  It runs as SlurmUser on the controller with a hostlist of nodes to power up.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/resumeprogram-ipmi-power-on/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BMC_SUFFIX = "-bmc" -- BMC hostname is the node name plus this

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
local failed = 0
for node in sh("scontrol show hostnames " .. hostlist):gmatch("[^\n]+") do
  if not run(string.format("sudo -n /usr/local/sbin/bmc-power %s%s on", node, BMC_SUFFIX)) then
    failed = failed + 1
    run(string.format("logger -t resume 'power on failed for %s'", node))
  end
end
os.exit(failed == 0 and 0 or 1)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BMC_SUFFIX` | `"-bmc"` | BMC hostname is the node name plus this |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
ResumeProgram=/etc/slurm/resumeprogram-ipmi-power-on.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: node[001-002]; `scontrol show hostnames` prints "node001\nnode002" | exit 0; runs `bmc-power node001-bmc on`; runs `bmc-power node002-bmc on` |
| arguments: node001; `scontrol show hostnames` prints "node001"; `bmc-power` exits 1 | exit 1; runs `power on failed for node001` |
| arguments: node001; reboot | exit 1; does not run `scontrol` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs on the controller as SlurmUser. The BMC credentials it needs should come from a root-owned file or a restricted sudo rule, never from the script itself.
- Needs a Lua interpreter on the controller host.
- /usr/local/sbin/bmc-power stands for your own wrapper around ipmitool or Redfish that holds the credentials.

{% endraw %}
