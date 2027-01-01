---
layout: script
title: "Check clock synchronization before each job"
seo_title: "Check clock synchronization before each job (Slurm Prolog)"
description: "Verify with chronyc that the node's clock is synchronized before running a job. Clock skew breaks munge authentication, make-based builds and distributed..."
summary: "Verify with chronyc that the node's clock is synchronized before running a job. Clock skew breaks munge authentication, make-based builds and distributed training checkpoints."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-check-time-sync.lua"
download: /assets/slurm-lua/prolog-check-time-sync.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua check clock synchronization before each job", "slurm prolog programs", "prolog check time sync"]
related:
  - { slug: prolog-check-ib-link, title: "Check the InfiniBand link before each job" }
  - { slug: prolog-create-job-scratch, title: "Create a per-job scratch directory in the Prolog" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
  - { slug: prolog-check-mounts, title: "Verify required filesystems before each job" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-check-time-sync.lua](/assets/slurm-lua/prolog-check-time-sync.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-check-time-sync.lua
  Check clock synchronization before each job

  Verify with chronyc that the node's clock is synchronized before running a
  job. Clock skew breaks munge authentication, make-based builds and
  distributed training checkpoints.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-time-sync/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_OFFSET_SECONDS = 1.0

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local tracking = sh("chronyc -n tracking")
local offset = tonumber(tracking:match("System time%s*:%s*([%d%.]+) seconds"))
local leap = tracking:match("Leap status%s*:%s*([^\n]+)") or ""
if offset == nil then os.exit(0) end
if offset > MAX_OFFSET_SECONDS or leap:find("Not synchronised", 1, true) then
  drain(string.format("prolog: clock offset %.3f s, leap status %s", offset, leap))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_OFFSET_SECONDS` | `1.0` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-check-time-sync.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `chronyc` prints "System time     : 0.000012345 seconds fast …" | exit 0 |
| `chronyc` prints "System time     : 4.200000000 seconds slow …" | exit 1; runs `clock offset 4.200 s` |
| a normal job environment | exit 0 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.
- Nodes without chrony are skipped rather than drained.

{% endraw %}
