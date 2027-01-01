---
layout: script
title: "Health check: GPU ECC and retired pages"
seo_title: "Health check: GPU ECC and retired pages"
description: "Drain the node when a GPU reports uncorrected ECC errors or has pages pending retirement, both signs that the card needs a reset or replacement before it..."
summary: "Drain the node when a GPU reports uncorrected ECC errors or has pages pending retirement, both signs that the card needs a reset or replacement before it corrupts a job."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-gpu-errors.lua"
download: /assets/slurm-lua/healthcheck-gpu-errors.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: gpu ecc and retired pages", "slurm node health checks", "healthcheck gpu errors"]
related:
  - { slug: healthcheck-ib-link, title: "Health check: InfiniBand port state and rate" }
  - { slug: healthcheck-time-sync, title: "Health check: clock is synchronized" }
  - { slug: healthcheck-idle-load, title: "Health check: high load on a node with no jobs" }
  - { slug: healthcheck-swap-usage, title: "Health check: swap usage" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-gpu-errors.lua](/assets/slurm-lua/healthcheck-gpu-errors.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-gpu-errors.lua
  Health check: GPU ECC and retired pages

  Drain the node when a GPU reports uncorrected ECC errors or has pages
  pending retirement, both signs that the card needs a reset or replacement
  before it corrupts a job.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-gpu-errors/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_UNCORRECTED = 0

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

local out = sh("nvidia-smi --query-gpu=index,ecc.errors.uncorrected.aggregate.total,retired_pages.pending --format=csv,noheader,nounits")
for line in out:gmatch("[^\n]+") do
  local index, ecc, pending = line:match("^(%d+),%s*([^,]+),%s*(%S+)")
  if index and ((tonumber(ecc) or 0) > MAX_UNCORRECTED or pending == "Yes") then
    drain(string.format("health: GPU %s uncorrected_ecc=%s retire_pending=%s", index, ecc, pending))
    os.exit(1)
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_UNCORRECTED` | `0` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-gpu-errors.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURMD_NODENAME=g1; `nvidia-smi` prints "0, 0, No\n1, [N/A], [N/A]" | exit 0 |
| SLURMD_NODENAME=g1; `nvidia-smi` prints "0, 0, No\n1, 0, Yes" | exit 1; runs `GPU 1 uncorrected_ecc=0 retire_pending=Yes` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
