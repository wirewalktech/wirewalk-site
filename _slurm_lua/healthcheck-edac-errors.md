---
layout: script
title: "Health check: uncorrectable memory errors"
seo_title: "Health check: uncorrectable memory errors"
description: "Drain the node when the kernel's EDAC counters show uncorrectable memory errors, or correctable errors above a threshold that usually precedes a DIMM failure."
summary: "Drain the node when the kernel's EDAC counters show uncorrectable memory errors, or correctable errors above a threshold that usually precedes a DIMM failure."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-edac-errors.lua"
download: /assets/slurm-lua/healthcheck-edac-errors.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: uncorrectable memory errors", "slurm node health checks", "healthcheck edac errors"]
related:
  - { slug: healthcheck-kernel-version, title: "Health check: node runs the expected kernel" }
  - { slug: healthcheck-filesystems, title: "Health check: required filesystems are mounted" }
  - { slug: healthcheck-disk-space, title: "Health check: local disk space and inodes" }
  - { slug: healthcheck-memory-size, title: "Health check: installed memory matches expectation" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-edac-errors.lua](/assets/slurm-lua/healthcheck-edac-errors.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-edac-errors.lua
  Health check: uncorrectable memory errors

  Drain the node when the kernel's EDAC counters show uncorrectable memory
  errors, or correctable errors above a threshold that usually precedes a
  DIMM failure.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-edac-errors/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CORRECTABLE = 1000 -- since boot
local MAX_CONTROLLERS = 8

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

local ue, ce = 0, 0
for controller = 0, MAX_CONTROLLERS - 1 do
  ue = ue + (tonumber(read_file(string.format("/sys/devices/system/edac/mc/mc%d/ue_count", controller)) or "") or 0)
  ce = ce + (tonumber(read_file(string.format("/sys/devices/system/edac/mc/mc%d/ce_count", controller)) or "") or 0)
end
if ue > 0 or ce > MAX_CORRECTABLE then
  drain(string.format("health: memory errors uncorrectable=%d correctable=%d", ue, ce))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_CORRECTABLE` | `1000` | since boot |
| `MAX_CONTROLLERS` | `8` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-edac-errors.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; /sys/devices/system/edac/mc/mc0/ue_count contains "1"; /sys/devices/system/edac/mc/mc0/ce_count contains "4" | exit 1; runs `uncorrectable=1 correctable=4` |
| SLURMD_NODENAME=n1; /sys/devices/system/edac/mc/mc0/ue_count contains "0"; /sys/devices/system/edac/mc/mc0/ce_count contains "12" | exit 0 |
| SLURMD_NODENAME=n1 | exit 0 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
