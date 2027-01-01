---
layout: script
title: "Put a job's GPUs in exclusive-process mode"
seo_title: "Put a job's GPUs in exclusive-process mode (Slurm Prolog)"
description: "Set the compute mode of the GPUs allocated to the job to EXCLUSIVE_PROCESS, so a second process cannot silently share a GPU and halve everyone's throughput."
summary: "Set the compute mode of the GPUs allocated to the job to EXCLUSIVE_PROCESS, so a second process cannot silently share a GPU and halve everyone's throughput."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-gpu-exclusive-process-mode.lua"
download: /assets/slurm-lua/prolog-gpu-exclusive-process-mode.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua put a job's gpus in exclusive-process mode", "slurm prolog programs", "prolog gpu exclusive process mode"]
related:
  - { slug: prolog-log-job-start, title: "Log job starts on the compute node" }
  - { slug: prolog-check-local-disk, title: "Check local disk space before each job" }
  - { slug: prolog-check-time-sync, title: "Check clock synchronization before each job" }
  - { slug: prolog-check-ib-link, title: "Check the InfiniBand link before each job" }
  - { slug: require-whole-node-cpu-multiples, title: "Require whole-node CPU counts on exclusive partitions" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-gpu-exclusive-process-mode.lua](/assets/slurm-lua/prolog-gpu-exclusive-process-mode.lua){: .download-link} 50 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-gpu-exclusive-process-mode.lua
  Put a job's GPUs in exclusive-process mode

  Set the compute mode of the GPUs allocated to the job to
  EXCLUSIVE_PROCESS, so a second process cannot silently share a GPU and
  halve everyone's throughput.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-gpu-exclusive-process-mode/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-gpu-exclusive-process-mode"  -- syslog tag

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

local gpus = env("SLURM_JOB_GPUS")
if gpus == nil then os.exit(0) end
for index in gpus:gmatch("%d+") do
  if not run(string.format("nvidia-smi -i %s -c EXCLUSIVE_PROCESS >/dev/null", index)) then
    log("could not set compute mode on GPU %s", index)
  end
end
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-gpu-exclusive-process-mode.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_GPUS=0,3 | exit 0; runs `nvidia-smi -i 0 -c EXCLUSIVE_PROCESS`; runs `nvidia-smi -i 3 -c EXCLUSIVE_PROCESS` |
| a normal job environment | exit 0; does not run `nvidia-smi` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Breaks workflows that deliberately run several processes per GPU without MPS. Reset the mode in the Epilog.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
