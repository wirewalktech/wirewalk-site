---
layout: script
title: "Check GPU health before each job"
seo_title: "Check GPU health before each job (Slurm Prolog)"
description: "Query nvidia-smi before a GPU job starts and drain the node if a GPU has fallen off the bus or reports uncorrected ECC errors, so the job is requeued..."
summary: "Query nvidia-smi before a GPU job starts and drain the node if a GPU has fallen off the bus or reports uncorrected ECC errors, so the job is requeued elsewhere instead of failing."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-check-gpu-health.lua"
download: /assets/slurm-lua/prolog-check-gpu-health.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua check gpu health before each job", "slurm prolog programs", "prolog check gpu health"]
related:
  - { slug: prolog-check-mounts, title: "Verify required filesystems before each job" }
  - { slug: prolog-drop-caches, title: "Drop the page cache before each job" }
  - { slug: prolog-check-free-memory, title: "Check available memory before each job" }
  - { slug: prolog-check-foreign-processes, title: "Refuse to start on nodes with stray user processes" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-check-gpu-health.lua](/assets/slurm-lua/prolog-check-gpu-health.lua){: .download-link} 62 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-check-gpu-health.lua
  Check GPU health before each job

  Query nvidia-smi before a GPU job starts and drain the node if a GPU has
  fallen off the bus or reports uncorrected ECC errors, so the job is
  requeued elsewhere instead of failing.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-gpu-health/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_UNCORRECTED = 0 -- uncorrected ECC errors tolerated since driver load

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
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

if env("SLURM_JOB_GPUS") == nil and env("CUDA_VISIBLE_DEVICES") == nil then os.exit(0) end
local out = sh("nvidia-smi --query-gpu=index,ecc.errors.uncorrected.volatile.total --format=csv,noheader,nounits")
if out == "" then
  drain("prolog: nvidia-smi returned nothing (driver or GPU failure)")
  os.exit(1)
end
for line in out:gmatch("[^\n]+") do
  local index, errors = line:match("^(%d+),%s*(%S+)")
  if index == nil or line:lower():find("lost", 1, true) or line:lower():find("error", 1, true) then
    drain("prolog: GPU fault: " .. line)
    os.exit(1)
  end
  if tonumber(errors) and tonumber(errors) > MAX_UNCORRECTED then
    drain(string.format("prolog: GPU %s has %s uncorrected ECC errors", index, errors))
    os.exit(1)
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_UNCORRECTED` | `0` | uncorrected ECC errors tolerated since driver load |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-check-gpu-health.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_GPUS=0,1; `nvidia-smi` prints "0, 0\n1, 0" | exit 0 |
| SLURM_JOB_GPUS=0,1; `nvidia-smi` prints "0, 0\n1, 3" | exit 1; runs `Reason='prolog: GPU 1 has 3 uncorrected ECC errors'` |
| SLURM_JOB_GPUS=0; `nvidia-smi` prints nothing | exit 1; runs `State=DRAIN` |
| a normal job environment | exit 0; does not run `nvidia-smi` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.
- GPUs without ECC report [N/A], which the script treats as healthy.

{% endraw %}
