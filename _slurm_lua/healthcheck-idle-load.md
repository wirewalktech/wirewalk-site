---
layout: script
title: "Health check: high load on a node with no jobs"
seo_title: "Health check: high load on a node with no jobs"
description: "Drain a node that shows a high load average while Slurm has no job running on it. Something is consuming the node outside the scheduler: a stuck process..."
summary: "Drain a node that shows a high load average while Slurm has no job running on it. Something is consuming the node outside the scheduler: a stuck process, a user's ssh session, a runaway daemon."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-idle-load.lua"
download: /assets/slurm-lua/healthcheck-idle-load.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: high load on a node with no jobs", "slurm node health checks", "healthcheck idle load"]
related:
  - { slug: healthcheck-swap-usage, title: "Health check: swap usage" }
  - { slug: healthcheck-cpu-count, title: "Health check: all CPUs are online" }
  - { slug: healthcheck-temperature, title: "Health check: CPU temperature" }
  - { slug: healthcheck-services, title: "Health check: required system services are running" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-idle-load.lua](/assets/slurm-lua/healthcheck-idle-load.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-idle-load.lua
  Health check: high load on a node with no jobs

  Drain a node that shows a high load average while Slurm has no job running
  on it. Something is consuming the node outside the scheduler: a stuck
  process, a user's ssh session, a runaway daemon.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-idle-load/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_IDLE_LOAD = 4.0 -- five-minute load average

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

local load = tonumber((read_file("/proc/loadavg") or ""):match("^%S+ (%S+)")) or 0
if load < MAX_IDLE_LOAD then os.exit(0) end
local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
if sh("squeue -h -o %A -w " .. node .. " -t running") == "" then
  drain(string.format("health: load %.1f with no jobs running", load))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_IDLE_LOAD` | `4.0` | five-minute load average |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-idle-load.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; `squeue` prints nothing; /proc/loadavg contains "9.10 8.50 7.00 3/900 1234" | exit 1; runs `load 8.5 with no jobs running` |
| SLURMD_NODENAME=n1; `squeue` prints "4242"; /proc/loadavg contains "9.10 8.50 7.00 3/900 1234" | exit 0 |
| SLURMD_NODENAME=n1; /proc/loadavg contains "0.10 0.20 0.10 1/900 1234" | exit 0; does not run `squeue` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
