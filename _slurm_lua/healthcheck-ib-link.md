---
layout: script
title: "Health check: InfiniBand port state and rate"
seo_title: "Health check: InfiniBand port state and rate"
description: "Drain the node when its InfiniBand port is not Active or has negotiated below the expected rate, reading the values from sysfs so no extra tools are needed."
summary: "Drain the node when its InfiniBand port is not Active or has negotiated below the expected rate, reading the values from sysfs so no extra tools are needed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-ib-link.lua"
download: /assets/slurm-lua/healthcheck-ib-link.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: infiniband port state and rate", "slurm node health checks", "healthcheck ib link"]
related:
  - { slug: healthcheck-time-sync, title: "Health check: clock is synchronized" }
  - { slug: healthcheck-idle-load, title: "Health check: high load on a node with no jobs" }
  - { slug: healthcheck-swap-usage, title: "Health check: swap usage" }
  - { slug: healthcheck-cpu-count, title: "Health check: all CPUs are online" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-ib-link.lua](/assets/slurm-lua/healthcheck-ib-link.lua){: .download-link} 59 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-ib-link.lua
  Health check: InfiniBand port state and rate

  Drain the node when its InfiniBand port is not Active or has negotiated
  below the expected rate, reading the values from sysfs so no extra tools
  are needed.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-ib-link/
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
if state == "" then
  drain("health: InfiniBand device missing (" .. PORT .. ")")
  os.exit(1)
end
if not state:find("ACTIVE", 1, true) or (rate ~= nil and rate < MIN_RATE_GBPS) then
  drain(string.format("health: InfiniBand state %s, rate %s Gb/s", state, tostring(rate)))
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
HealthCheckProgram=/etc/slurm/healthcheck-ib-link.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; /sys/class/infiniband/mlx5_0/ports/1/state contains "4: ACTIVE"; /sys/class/infiniband/mlx5_0/ports/1/rate contains "200 Gb/sec (4X HDR)" | exit 0 |
| SLURMD_NODENAME=n1; /sys/class/infiniband/mlx5_0/ports/1/state contains "2: INIT" | exit 1; runs `InfiniBand state 2: INIT` |
| SLURMD_NODENAME=n1 | exit 1; runs `InfiniBand device missing` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
