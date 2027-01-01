---
layout: script
title: "Health check: CPU temperature"
seo_title: "Health check: CPU temperature (Slurm HealthCheckProgram)"
description: "Drain the node when any thermal zone reports a temperature above a threshold, before thermal throttling silently halves the node's performance or the BMC..."
summary: "Drain the node when any thermal zone reports a temperature above a threshold, before thermal throttling silently halves the node's performance or the BMC powers it off."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-temperature.lua"
download: /assets/slurm-lua/healthcheck-temperature.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: cpu temperature", "slurm node health checks", "healthcheck temperature"]
related:
  - { slug: healthcheck-services, title: "Health check: required system services are running" }
  - { slug: healthcheck-edac-errors, title: "Health check: uncorrectable memory errors" }
  - { slug: healthcheck-kernel-version, title: "Health check: node runs the expected kernel" }
  - { slug: healthcheck-filesystems, title: "Health check: required filesystems are mounted" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-temperature.lua](/assets/slurm-lua/healthcheck-temperature.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-temperature.lua
  Health check: CPU temperature

  Drain the node when any thermal zone reports a temperature above a
  threshold, before thermal throttling silently halves the node's
  performance or the BMC powers it off.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-temperature/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CELSIUS = 90
local MAX_ZONES = 16 -- thermal zones to scan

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

local hottest = 0
for zone = 0, MAX_ZONES - 1 do
  local raw = tonumber(read_file(string.format("/sys/class/thermal/thermal_zone%d/temp", zone)) or "")
  if raw and raw / 1000 > hottest then hottest = raw / 1000 end
end
if hottest > MAX_CELSIUS then
  drain(string.format("health: temperature %d C", math.floor(hottest)))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_CELSIUS` | `90` |  |
| `MAX_ZONES` | `16` | thermal zones to scan |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-temperature.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; /sys/class/thermal/thermal_zone0/temp contains "45000"; /sys/class/thermal/thermal_zone1/temp contains "97000" | exit 1; runs `temperature 97 C` |
| SLURMD_NODENAME=n1; /sys/class/thermal/thermal_zone0/temp contains "45000" | exit 0 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
