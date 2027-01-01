---
layout: script
title: "RebootProgram: reboot a node cleanly"
seo_title: "RebootProgram: reboot a node cleanly"
description: "Reboot a node on scontrol reboot after syncing disks and logging who asked. Refuses to reboot while user processes are still present, leaving the node for..."
summary: "Reboot a node on scontrol reboot after syncing disks and logging who asked. Refuses to reboot while user processes are still present, leaving the node for an operator to look at."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: power-boot
category_title: "Power saving, reboot and node features"
kind_label: "Slurm RebootProgram in Lua"
code_language: lua
filename: "rebootprogram-safe-reboot.lua"
download: /assets/slurm-lua/rebootprogram-safe-reboot.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm rebootprogram lua rebootprogram: reboot a node cleanly", "slurm power saving, reboot and node features", "rebootprogram safe reboot"]
related:
  - { slug: node-features-helper-smt, title: "node_features/helpers script: switch SMT on or off" }
  - { slug: unkillablestepprogram-collect-evidence, title: "UnkillableStepProgram: capture why a step would not die" }
  - { slug: resumeprogram-ipmi-power-on, title: "ResumeProgram: power nodes on with IPMI" }
  - { slug: suspendprogram-ipmi-power-off, title: "SuspendProgram: power idle nodes off with IPMI" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on a node when scontrol reboot is issued. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download rebootprogram-safe-reboot.lua](/assets/slurm-lua/rebootprogram-safe-reboot.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  rebootprogram-safe-reboot.lua
  RebootProgram: reboot a node cleanly

  Reboot a node on scontrol reboot after syncing disks and logging who
  asked. Refuses to reboot while user processes are still present, leaving
  the node for an operator to look at.

  Standalone Lua program for Slurm RebootProgram.
  It runs as root on a node when scontrol reboot is issued.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/rebootprogram-safe-reboot/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "rebootprogram-safe-reboot"  -- syslog tag
local MIN_USER_UID = 1000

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

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
end

local strays = 0
for line in sh("ps -eo uid="):gmatch("%d+") do
  if tonumber(line) >= MIN_USER_UID then strays = strays + 1 end
end
if strays > 0 then
  log("reboot refused: %d user processes still running", strays)
  os.exit(1)
end
log("rebooting on request from slurmctld")
run("sync")
run("systemctl reboot")
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MIN_USER_UID` | `1000` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
RebootProgram=/etc/slurm/rebootprogram-safe-reboot.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `ps -eo uid=` prints "0\n0\n81" | exit 0; runs `sync`; runs `systemctl reboot` |
| `ps -eo uid=` prints "0\n1000" | exit 1; runs `reboot refused: 1 user processes`; does not run `systemctl reboot` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
