---
layout: script
title: "Health check: installed memory matches expectation"
seo_title: "Health check: installed memory matches expectation"
description: "Drain the node when MemTotal is below what the node should have. A failed DIMM usually shows up as a machine that boots happily with less memory."
summary: "Drain the node when MemTotal is below what the node should have. A failed DIMM usually shows up as a machine that boots happily with less memory."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-memory-size.lua"
download: /assets/slurm-lua/healthcheck-memory-size.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: installed memory matches expectation", "slurm node health checks", "healthcheck memory size"]
related:
  - { slug: healthcheck-gpu-count, title: "Health check: all GPUs are visible" }
  - { slug: healthcheck-gpu-errors, title: "Health check: GPU ECC and retired pages" }
  - { slug: healthcheck-ib-link, title: "Health check: InfiniBand port state and rate" }
  - { slug: healthcheck-time-sync, title: "Health check: clock is synchronized" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-memory-size.lua](/assets/slurm-lua/healthcheck-memory-size.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-memory-size.lua
  Health check: installed memory matches expectation

  Drain the node when MemTotal is below what the node should have. A failed
  DIMM usually shows up as a machine that boots happily with less memory.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-memory-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXPECTED_GB = 256
local TOLERANCE = 0.95 -- kernel reserves a little; drain below this share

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

local total_kb = tonumber((read_file("/proc/meminfo") or ""):match("MemTotal:%s+(%d+)"))
if total_kb == nil then os.exit(0) end
local total_gb = total_kb / 1024 / 1024
if total_gb < EXPECTED_GB * TOLERANCE then
  drain(string.format("health: %d GB memory, expected %d GB (DIMM failure?)", math.floor(total_gb), EXPECTED_GB))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXPECTED_GB` | `256` |  |
| `TOLERANCE` | `0.95` | kernel reserves a little; drain below this share |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-memory-size.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; /proc/meminfo contains "MemTotal:       263000000 kB" | exit 0 |
| SLURMD_NODENAME=n1; /proc/meminfo contains "MemTotal:       230000000 kB" | exit 1; runs `219 GB memory, expected 256 GB` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.
- Clusters with several node sizes need a table keyed by hostname instead of one constant.

{% endraw %}
