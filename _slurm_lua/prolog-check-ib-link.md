---
layout: script
title: "Check the InfiniBand link before each job"
seo_title: "Check the InfiniBand link before each job (Slurm Prolog)"
description: "Confirm the node's InfiniBand port is Active and at the expected rate before a job starts. A Lua script for Slurm with settings, install steps and test cases."
summary: "Confirm the node's InfiniBand port is Active and at the expected rate before a job starts. A port that renegotiated to a lower speed makes every MPI job on the node mysteriously slow."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-check-ib-link.lua"
download: /assets/slurm-lua/prolog-check-ib-link.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua check the infiniband link before each job", "slurm prolog programs", "prolog check ib link"]
related:
  - { slug: prolog-create-job-scratch, title: "Create a per-job scratch directory in the Prolog" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
  - { slug: prolog-check-mounts, title: "Verify required filesystems before each job" }
  - { slug: prolog-drop-caches, title: "Drop the page cache before each job" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-check-ib-link.lua](/assets/slurm-lua/prolog-check-ib-link.lua){: .download-link} 60 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-check-ib-link.lua
  Check the InfiniBand link before each job

  Confirm the node's InfiniBand port is Active and at the expected rate
  before a job starts. A port that renegotiated to a lower speed makes every
  MPI job on the node mysteriously slow.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-ib-link/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PORT = "/sys/class/infiniband/mlx5_0/ports/1"
local MIN_RATE_GBPS = 100

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Whole file as a string, or nil when it cannot be read.
local function read_file(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local data = fh:read("*a")
  fh:close()
  return data
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local state = (read_file(PORT .. "/state") or ""):gsub("%s+$", "")
local rate = tonumber((read_file(PORT .. "/rate") or ""):match("^(%d+)"))
if state == "" then os.exit(0) end
if not state:find("ACTIVE", 1, true) then
  drain("prolog: InfiniBand port state " .. state)
  os.exit(1)
end
if rate ~= nil and rate < MIN_RATE_GBPS then
  drain(string.format("prolog: InfiniBand link at %d Gb/s, expected %d", rate, MIN_RATE_GBPS))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PORT` | `"/sys/class/infiniband/mlx5_0/ports/1"` |  |
| `MIN_RATE_GBPS` | `100` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-check-ib-link.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| /sys/class/infiniband/mlx5_0/ports/1/state contains "4: ACTIVE"; /sys/class/infiniband/mlx5_0/ports/1/rate contains "100 Gb/sec (4X EDR)" | exit 0 |
| /sys/class/infiniband/mlx5_0/ports/1/state contains "4: ACTIVE"; /sys/class/infiniband/mlx5_0/ports/1/rate contains "40 Gb/sec (4X QDR)" | exit 1; runs `link at 40 Gb/s, expected 100` |
| /sys/class/infiniband/mlx5_0/ports/1/state contains "1: DOWN" | exit 1; runs `port state 1: DOWN` |
| a normal job environment | exit 0 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
