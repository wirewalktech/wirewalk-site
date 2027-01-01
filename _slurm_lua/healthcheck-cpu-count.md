---
layout: script
title: "Health check: all CPUs are online"
seo_title: "Health check: all CPUs are online (Slurm HealthCheckProgram)"
description: "Drain the node when the number of online CPUs is lower than expected. Catches cores taken offline by hardware errors and nodes that booted with the wrong..."
summary: "Drain the node when the number of online CPUs is lower than expected. Catches cores taken offline by hardware errors and nodes that booted with the wrong SMT setting."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-cpu-count.lua"
download: /assets/slurm-lua/healthcheck-cpu-count.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: all cpus are online", "slurm node health checks", "healthcheck cpu count"]
related:
  - { slug: healthcheck-temperature, title: "Health check: CPU temperature" }
  - { slug: healthcheck-services, title: "Health check: required system services are running" }
  - { slug: healthcheck-edac-errors, title: "Health check: uncorrectable memory errors" }
  - { slug: healthcheck-kernel-version, title: "Health check: node runs the expected kernel" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-cpu-count.lua](/assets/slurm-lua/healthcheck-cpu-count.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-cpu-count.lua
  Health check: all CPUs are online

  Drain the node when the number of online CPUs is lower than expected.
  Catches cores taken offline by hardware errors and nodes that booted with
  the wrong SMT setting.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-cpu-count/
  Wirewalk Advisory. Provided as is, without warranty.
]]


-- Settings. Edit these for your site.
local EXPECTED_CPUS = 128 -- logical CPUs, as in the node's slurm.conf definition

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

local online = tonumber(sh("getconf _NPROCESSORS_ONLN"))
if online ~= nil and online ~= EXPECTED_CPUS then
  drain(string.format("health: %d CPUs online, expected %d", online, EXPECTED_CPUS))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXPECTED_CPUS` | `128` | logical CPUs, as in the node's slurm.conf definition |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-cpu-count.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have and check the exit code.

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; `getconf` prints "128" | exit 0 |
| SLURMD_NODENAME=n1; `getconf` prints "64" | exit 1; runs `64 CPUs online, expected 128` |

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
