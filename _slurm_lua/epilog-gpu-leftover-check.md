---
layout: script
title: "Find GPU processes left behind after a job"
seo_title: "Find GPU processes left behind after a job (Slurm Epilog)"
description: "After a GPU job ends, check that nothing is still running on its GPUs. Leftover processes are killed; if they will not die the node is drained before the..."
summary: "After a GPU job ends, check that nothing is still running on its GPUs. Leftover processes are killed; if they will not die the node is drained before the next job inherits a busy GPU."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-gpu-leftover-check.lua"
download: /assets/slurm-lua/epilog-gpu-leftover-check.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua find gpu processes left behind after a job", "slurm epilog programs", "epilog gpu leftover check"]
related:
  - { slug: epilog-log-oom-kills, title: "Record kernel OOM kills that happened during a job" }
  - { slug: epilog-log-job-end, title: "Log job ends on the compute node" }
  - { slug: epilog-reset-gpu-settings, title: "Reset GPU compute mode and power limits after a job" }
  - { slug: epilog-unmount-fuse, title: "Unmount FUSE filesystems a job left behind" }
  - { slug: warn-late-sbatch-directives, title: "Warn about #SBATCH lines after the first command" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-gpu-leftover-check.lua](/assets/slurm-lua/epilog-gpu-leftover-check.lua){: .download-link} 61 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-gpu-leftover-check.lua
  Find GPU processes left behind after a job

  After a GPU job ends, check that nothing is still running on its GPUs.
  Leftover processes are killed; if they will not die the node is drained
  before the next job inherits a busy GPU.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-gpu-leftover-check/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local gpus = env("SLURM_JOB_GPUS")
if gpus == nil then os.exit(0) end
local query = "nvidia-smi --query-compute-apps=pid --format=csv,noheader -i " .. gpus
local pids = sh(query)
if pids == "" then os.exit(0) end
for pid in pids:gmatch("%d+") do run("kill -KILL " .. pid) end
run("sleep 2")
if sh(query):match("%d+") then
  drain("epilog: GPU processes survived job " .. env("SLURM_JOB_ID", "?"))
  os.exit(1)
end
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-gpu-leftover-check.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_GPUS=0,1; `nvidia-smi` prints nothing | exit 0; does not run `kill` |
| SLURM_JOB_GPUS=0; `nvidia-smi` prints "31337" | exit 1; runs `kill -KILL 31337`; runs `GPU processes survived job 4242` |
| a normal job environment | exit 0; does not run `nvidia-smi` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- An Epilog that exits non-zero drains the node. Keep clean-up steps tolerant of things that are already gone.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.
- On shared GPU nodes another job may legitimately be using a different GPU; the query is limited to this job's indexes for that reason.

{% endraw %}
