---
layout: script
title: "Health check: local disk space and inodes"
seo_title: "Health check: local disk space and inodes"
description: "Drain the node when any listed local filesystem is above its usage threshold, by space or by inodes."
summary: "Drain the node when any listed local filesystem is above its usage threshold, by space or by inodes. A full /var or /tmp breaks slurmd in ways that look like job failures."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-disk-space.lua"
download: /assets/slurm-lua/healthcheck-disk-space.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: local disk space and inodes", "slurm node health checks", "healthcheck disk space"]
related:
  - { slug: healthcheck-memory-size, title: "Health check: installed memory matches expectation" }
  - { slug: healthcheck-gpu-count, title: "Health check: all GPUs are visible" }
  - { slug: healthcheck-gpu-errors, title: "Health check: GPU ECC and retired pages" }
  - { slug: healthcheck-ib-link, title: "Health check: InfiniBand port state and rate" }
  - { slug: prolog-check-local-disk, title: "Check local disk space before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-disk-space.lua](/assets/slurm-lua/healthcheck-disk-space.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-disk-space.lua
  Health check: local disk space and inodes

  Drain the node when any listed local filesystem is above its usage
  threshold, by space or by inodes. A full /var or /tmp breaks slurmd in
  ways that look like job failures.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-disk-space/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LIMITS = { ["/"] = 95, ["/var"] = 90, ["/tmp"] = 95 } -- path -> percent used that drains the node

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

for path, limit in pairs(LIMITS) do
  local space = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", path)))
  local inodes = tonumber(sh(string.format("df -Pi %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", path)))
  if (space and space >= limit) or (inodes and inodes >= limit) then
    drain(string.format("health: %s at %d%% space, %d%% inodes", path, space or 0, inodes or 0))
    os.exit(1)
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LIMITS` | `{ ["/"] = 95, ["/var"] = 90, ["/tmp"] = 95 }` | path -> percent used that drains the node |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-disk-space.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=n1; `df -P` prints "40"; `df -Pi` prints "3" | exit 0 |
| SLURMD_NODENAME=n1; `df -P` prints "40"; `df -Pi` prints "100" | exit 1; runs `100% inodes` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
