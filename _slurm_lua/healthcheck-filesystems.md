---
layout: script
title: "Health check: required filesystems are mounted"
seo_title: "Health check: required filesystems are mounted"
description: "Drain the node when a required filesystem is missing from /proc/mounts or is mounted read-only when it should be writable."
summary: "Drain the node when a required filesystem is missing from /proc/mounts or is mounted read-only when it should be writable."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: health-checks
category_title: "Node health checks"
kind_label: "Slurm HealthCheckProgram in Lua"
code_language: lua
filename: "healthcheck-filesystems.lua"
download: /assets/slurm-lua/healthcheck-filesystems.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm healthcheckprogram lua health check: required filesystems are mounted", "slurm node health checks", "healthcheck filesystems"]
related:
  - { slug: healthcheck-disk-space, title: "Health check: local disk space and inodes" }
  - { slug: healthcheck-memory-size, title: "Health check: installed memory matches expectation" }
  - { slug: healthcheck-gpu-count, title: "Health check: all GPUs are visible" }
  - { slug: healthcheck-gpu-errors, title: "Health check: GPU ECC and retired pages" }
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on every node at HealthCheckInterval. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download healthcheck-filesystems.lua](/assets/slurm-lua/healthcheck-filesystems.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  healthcheck-filesystems.lua
  Health check: required filesystems are mounted

  Drain the node when a required filesystem is missing from /proc/mounts or
  is mounted read-only when it should be writable.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-filesystems/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local REQUIRED = { ["/home"] = true, ["/scratch"] = true, ["/apps"] = false } -- path -> must be writable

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

local mounts = read_file("/proc/mounts") or ""
for path, want_rw in pairs(REQUIRED) do
  local options = mounts:match("%S+ " .. path:gsub("%p", "%%%0") .. " %S+ (%S+)")
  if options == nil then
    drain("health: " .. path .. " not mounted")
    os.exit(1)
  elseif want_rw and ("," .. options .. ","):find(",ro,", 1, true) then
    drain("health: " .. path .. " is read-only")
    os.exit(1)
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `REQUIRED` | `{ ["/home"] = true, ["/scratch"] = true, ["/apps"] = false }` | path -> must be writable |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
HealthCheckProgram=/etc/slurm/healthcheck-filesystems.lua
HealthCheckInterval=300
HealthCheckNodeState=ANY
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| /proc/mounts contains "a /home nfs rw,x 0 0\nb /scratch lustre rw …" | exit 0 |
| /proc/mounts contains "a /home nfs rw 0 0\nb /scratch lustre ro,x …" | exit 1; runs `Reason='health: /scratch is read-only'` |
| /proc/mounts contains "a /home nfs rw 0 0" | exit 1; runs `not mounted` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- HealthCheckProgram runs on every node at HealthCheckInterval. It must finish in well under a minute; slurmd kills it otherwise.
- The script drains the node itself with a specific reason. Undrain after fixing with: scontrol update NodeName=<node> State=RESUME
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
