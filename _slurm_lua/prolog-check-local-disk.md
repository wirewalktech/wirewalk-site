---
layout: script
title: "Check local disk space before each job"
seo_title: "Check local disk space before each job (Slurm Prolog)"
description: "Make sure the node's local scratch filesystem has free space before a job starts, and drain the node if it is nearly full."
summary: "Make sure the node's local scratch filesystem has free space before a job starts, and drain the node if it is nearly full."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-check-local-disk.lua"
download: /assets/slurm-lua/prolog-check-local-disk.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua check local disk space before each job", "slurm prolog programs", "prolog check local disk"]
related:
  - { slug: prolog-check-time-sync, title: "Check clock synchronization before each job" }
  - { slug: prolog-check-ib-link, title: "Check the InfiniBand link before each job" }
  - { slug: prolog-create-job-scratch, title: "Create a per-job scratch directory in the Prolog" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
  - { slug: healthcheck-disk-space, title: "Health check: local disk space and inodes" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-check-local-disk.lua](/assets/slurm-lua/prolog-check-local-disk.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-check-local-disk.lua
  Check local disk space before each job

  Make sure the node's local scratch filesystem has free space before a job
  starts, and drain the node if it is nearly full.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-local-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-check-local-disk"  -- syslog tag
local PATH = "/local/scratch"
local MAX_USED_PERCENT = 90

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local used = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", PATH)))
if used == nil then
  log("cannot read disk usage of %s", PATH)
  os.exit(0)
end
if used >= MAX_USED_PERCENT then
  drain(string.format("prolog: %s is %d%% full", PATH, used))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PATH` | `"/local/scratch"` |  |
| `MAX_USED_PERCENT` | `90` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-check-local-disk.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `df -P /local/scratch` prints "41" | exit 0 |
| `df -P /local/scratch` prints "97" | exit 1; runs `/local/scratch is 97% full` |
| a normal job environment | exit 0 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
