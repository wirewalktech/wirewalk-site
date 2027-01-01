---
layout: script
title: "Check available memory before each job"
seo_title: "Check available memory before each job (Slurm Prolog)"
description: "Compare MemAvailable with a floor before starting a job. Catches nodes where a leaked tmpfs or runaway daemon has eaten the memory Slurm believes is free."
summary: "Compare MemAvailable with a floor before starting a job. Catches nodes where a leaked tmpfs or runaway daemon has eaten the memory Slurm believes is free."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-check-free-memory.lua"
download: /assets/slurm-lua/prolog-check-free-memory.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua check available memory before each job", "slurm prolog programs", "prolog check free memory"]
related:
  - { slug: prolog-check-foreign-processes, title: "Refuse to start on nodes with stray user processes" }
  - { slug: prolog-set-cpu-governor, title: "Set the CPU governor to performance for each job" }
  - { slug: prolog-gpu-exclusive-process-mode, title: "Put a job's GPUs in exclusive-process mode" }
  - { slug: prolog-log-job-start, title: "Log job starts on the compute node" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-check-free-memory.lua](/assets/slurm-lua/prolog-check-free-memory.lua){: .download-link} 69 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-check-free-memory.lua
  Check available memory before each job

  Compare MemAvailable with a floor before starting a job. Catches nodes
  where a leaked tmpfs or runaway daemon has eaten the memory Slurm believes
  is free.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-free-memory/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-check-free-memory"  -- syslog tag
local MIN_FRACTION = 0.8 -- an idle node should have at least this share of memory available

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

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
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

local meminfo = read_file("/proc/meminfo") or ""
local total = tonumber(meminfo:match("MemTotal:%s+(%d+)")) or 0
local avail = tonumber(meminfo:match("MemAvailable:%s+(%d+)")) or 0
if env("SLURM_JOB_EXCLUSIVE") ~= nil and total > 0 and avail / total < MIN_FRACTION then
  log("only %d%% of memory available before exclusive job", math.floor(100 * avail / total))
  drain(string.format("prolog: %d%% memory available on idle node", math.floor(100 * avail / total)))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MIN_FRACTION` | `0.8` | an idle node should have at least this share of memory available |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-check-free-memory.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_EXCLUSIVE=1; /proc/meminfo contains "MemTotal: 1000000 kB\nMemAvailable: 950000 …" | exit 0 |
| SLURM_JOB_EXCLUSIVE=1; /proc/meminfo contains "MemTotal: 1000000 kB\nMemAvailable: 300000 …" | exit 1; runs `30% memory available` |
| /proc/meminfo contains "MemTotal: 1000000 kB\nMemAvailable: 300000 …" | exit 0 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
