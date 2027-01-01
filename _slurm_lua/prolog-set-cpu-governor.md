---
layout: script
title: "Set the CPU governor to performance for each job"
seo_title: "Set the CPU governor to performance for each job"
description: "Switch the CPU frequency governor to performance when a job starts on a node, for clusters that let idle nodes drop to powersave."
summary: "Switch the CPU frequency governor to performance when a job starts on a node, for clusters that let idle nodes drop to powersave. The matching Epilog switches it back."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-set-cpu-governor.lua"
download: /assets/slurm-lua/prolog-set-cpu-governor.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua set the cpu governor to performance for each job", "slurm prolog programs", "prolog set cpu governor"]
related:
  - { slug: prolog-gpu-exclusive-process-mode, title: "Put a job's GPUs in exclusive-process mode" }
  - { slug: prolog-log-job-start, title: "Log job starts on the compute node" }
  - { slug: prolog-check-local-disk, title: "Check local disk space before each job" }
  - { slug: prolog-check-time-sync, title: "Check clock synchronization before each job" }
  - { slug: epilog-restore-cpu-governor, title: "Return the CPU governor to powersave after a job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-set-cpu-governor.lua](/assets/slurm-lua/prolog-set-cpu-governor.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-set-cpu-governor.lua
  Set the CPU governor to performance for each job

  Switch the CPU frequency governor to performance when a job starts on a
  node, for clusters that let idle nodes drop to powersave. The matching
  Epilog switches it back.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-set-cpu-governor/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-set-cpu-governor"  -- syslog tag
local GOVERNOR = "performance"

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

if not run("cpupower frequency-set -g " .. GOVERNOR .. " >/dev/null") then
  log("cpupower failed to set governor %s", GOVERNOR)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `GOVERNOR` | `"performance"` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-set-cpu-governor.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `cpupower frequency-set -g performance` |
| a normal job environment; `cpupower` exits 1 | exit 0; runs `logger -t` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A failure here is logged and ignored on purpose; a missing cpupower binary should not drain the node.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
