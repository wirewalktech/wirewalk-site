---
layout: script
title: "Reset GPU compute mode and power limits after a job"
seo_title: "Reset GPU compute mode and power limits after a job"
description: "Return the job's GPUs to default compute mode and clear any application clock settings when the job ends, undoing what a Prolog or the user changed."
summary: "Return the job's GPUs to default compute mode and clear any application clock settings when the job ends, undoing what a Prolog or the user changed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-reset-gpu-settings.lua"
download: /assets/slurm-lua/epilog-reset-gpu-settings.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua reset gpu compute mode and power limits after a job", "slurm epilog programs", "epilog reset gpu settings"]
related:
  - { slug: epilog-unmount-fuse, title: "Unmount FUSE filesystems a job left behind" }
  - { slug: epilog-drain-on-full-disk, title: "Drain the node if local disk is full after a job" }
  - { slug: epilog-restore-cpu-governor, title: "Return the CPU governor to powersave after a job" }
  - { slug: epilog-remove-job-scratch, title: "Remove the per-job scratch directory in the Epilog" }
  - { slug: cap-time-limit, title: "Cap Slurm job time limits cluster-wide" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-reset-gpu-settings.lua](/assets/slurm-lua/epilog-reset-gpu-settings.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-reset-gpu-settings.lua
  Reset GPU compute mode and power limits after a job

  Return the job's GPUs to default compute mode and clear any application
  clock settings when the job ends, undoing what a Prolog or the user
  changed.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-reset-gpu-settings/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local gpus = env("SLURM_JOB_GPUS")
if gpus == nil then os.exit(0) end
for index in gpus:gmatch("%d+") do
  run(string.format("nvidia-smi -i %s -c DEFAULT >/dev/null", index))
  run(string.format("nvidia-smi -i %s -rac >/dev/null", index))
end
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-reset-gpu-settings.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_GPUS=2 | exit 0; runs `nvidia-smi -i 2 -c DEFAULT`; runs `nvidia-smi -i 2 -rac` |
| a normal job environment | exit 0; does not run `nvidia-smi` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
