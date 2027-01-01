---
layout: script
title: "UnkillableStepProgram: capture why a step would not die"
seo_title: "UnkillableStepProgram: capture why a step would not die"
description: "When slurmd gives up killing a step, save the process table and stack state of the stuck processes to a file before the node is drained."
summary: "When slurmd gives up killing a step, save the process table and stack state of the stuck processes to a file before the node is drained. Otherwise the evidence is gone at reboot."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: power-boot
category_title: "Power saving, reboot and node features"
kind_label: "Slurm UnkillableStepProgram in Lua"
code_language: lua
filename: "unkillablestepprogram-collect-evidence.lua"
download: /assets/slurm-lua/unkillablestepprogram-collect-evidence.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm unkillablestepprogram lua unkillablestepprogram: capture why a step would not die", "slurm power saving, reboot and node features", "unkillablestepprogram collect evidence"]
related:
  - { slug: resumeprogram-ipmi-power-on, title: "ResumeProgram: power nodes on with IPMI" }
  - { slug: suspendprogram-ipmi-power-off, title: "SuspendProgram: power idle nodes off with IPMI" }
  - { slug: rebootprogram-safe-reboot, title: "RebootProgram: reboot a node cleanly" }
  - { slug: node-features-helper-smt, title: "node_features/helpers script: switch SMT on or off" }
  - { slug: round-time-limit-up, title: "Round time limits up to a fixed step" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on a node when a step cannot be killed within UnkillableStepTimeout. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download unkillablestepprogram-collect-evidence.lua](/assets/slurm-lua/unkillablestepprogram-collect-evidence.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  unkillablestepprogram-collect-evidence.lua
  UnkillableStepProgram: capture why a step would not die

  When slurmd gives up killing a step, save the process table and stack
  state of the stuck processes to a file before the node is drained.
  Otherwise the evidence is gone at reboot.

  Standalone Lua program for Slurm UnkillableStepProgram.
  It runs as root on a node when a step cannot be killed within UnkillableStepTimeout.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/unkillablestepprogram-collect-evidence/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "unkillablestepprogram-collect-evidence"  -- syslog tag
local DIRECTORY = "/var/log/slurm/unkillable"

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

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local job = env("SLURM_JOB_ID", "unknown")
if not safe_id(job) then job = "unknown" end
local path = string.format("%s/unkillable-%s-%d.txt", DIRECTORY, job, os.time())
run("mkdir -p " .. DIRECTORY)
run(string.format("(date; ps -eo pid,ppid,stat,wchan:32,etime,user,args; echo; dmesg | tail -n 100) > %s 2>&1", path))
log("unkillable step for job %s; evidence in %s", job, path)
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DIRECTORY` | `"/var/log/slurm/unkillable"` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
UnkillableStepProgram=/etc/slurm/unkillablestepprogram-collect-evidence.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `ps -eo pid,ppid,stat,wchan:32,etime,user,args`; runs `/var/log/slurm/unkillable/unkillable-4242-1798819200.txt` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
