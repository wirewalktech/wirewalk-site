---
layout: script
title: "Health check: clock is synchronized"
seo_title: "Health check: clock is synchronized (Slurm HealthCheckProgram)"
description: "Drain the node when chrony reports the clock unsynchronized or off by more than a threshold. Munge rejects credentials from nodes whose clocks have drifted."
summary: "Drain the node when chrony reports the clock unsynchronized or off by more than a threshold. Munge rejects credentials from nodes whose clocks have drifted."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-time-sync.lua"
download: /assets/slurm-lua/healthcheck-time-sync.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: clock is synchronized", "slurm node health checks", "healthcheck time sync"]
related:
  - { slug: healthcheck-idle-load, title: "Health check: high load on a node with no jobs" }
  - { slug: healthcheck-swap-usage, title: "Health check: swap usage" }
  - { slug: healthcheck-cpu-count, title: "Health check: all CPUs are online" }
  - { slug: healthcheck-temperature, title: "Health check: CPU temperature" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-time-sync.lua](/assets/slurm-lua/healthcheck-time-sync.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-time-sync.lua
  Health check: clock is synchronized

  Drain the node when chrony reports the clock unsynchronized or off by more
  than a threshold. Munge rejects credentials from nodes whose clocks have
  drifted.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-time-sync/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_OFFSET_SECONDS = 0.5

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
if tracking == "" then
  drain("health: chronyd not answering")
  os.exit(1)
end
local offset = tonumber(tracking:match("System time%s*:%s*([%d%.]+) seconds")) or 0
if offset > MAX_OFFSET_SECONDS or tracking:find("Not synchronised", 1, true) then
  drain(string.format("health: clock offset %.3f s", offset))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_OFFSET_SECONDS` | `0.5` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-time-sync.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; `chronyc` prints "System time     : 0.000100 seconds fast of …" | exit 0 |
| SLURMD_NODENAME=n1; `chronyc` prints "System time     : 2.500000 seconds fast of …" | exit 1; runs `clock offset 2.500 s` |
| SLURMD_NODENAME=n1 | exit 1; runs `chronyd not answering` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
