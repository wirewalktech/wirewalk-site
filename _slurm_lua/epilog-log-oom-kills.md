---
layout: script
title: "Record kernel OOM kills that happened during a job"
seo_title: "Record kernel OOM kills that happened during a job"
description: "Scan the kernel log for out-of-memory kills since the job started and write them to syslog with the job id, so support can tell a user exactly which..."
summary: "Scan the kernel log for out-of-memory kills since the job started and write them to syslog with the job id, so support can tell a user exactly which process was killed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-log-oom-kills.lua"
download: /assets/slurm-lua/epilog-log-oom-kills.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua record kernel oom kills that happened during a job", "slurm epilog programs", "epilog log oom kills"]
related:
  - { slug: epilog-log-job-end, title: "Log job ends on the compute node" }
  - { slug: epilog-reset-gpu-settings, title: "Reset GPU compute mode and power limits after a job" }
  - { slug: epilog-unmount-fuse, title: "Unmount FUSE filesystems a job left behind" }
  - { slug: epilog-drain-on-full-disk, title: "Drain the node if local disk is full after a job" }
  - { slug: daytime-time-cap, title: "Apply a shorter time cap during working hours" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-log-oom-kills.lua](/assets/slurm-lua/epilog-log-oom-kills.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-log-oom-kills.lua
  Record kernel OOM kills that happened during a job

  Scan the kernel log for out-of-memory kills since the job started and
  write them to syslog with the job id, so support can tell a user exactly
  which process was killed.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-log-oom-kills/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "epilog-log-oom-kills"  -- syslog tag
local MAX_LINES = 5

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local started = tonumber(env("SLURM_JOB_START_TIME", "")) or (os.time() - 86400)
local out = sh(string.format("journalctl -k --since @%d --no-pager -g 'Out of memory|oom-kill'", started))
local count = 0
for line in out:gmatch("[^\n]+") do
  if line:find("Out of memory", 1, true) then
    count = count + 1
    if count <= MAX_LINES then log("job=%s %s", env("SLURM_JOB_ID", "?"), line:gsub("[%c']", " ")) end
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_LINES` | `5` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-log-oom-kills.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_START_TIME=1798815600; `journalctl -k --since @1798815600` prints "Jan 01 kernel: Out of memory: Killed proces…" | exit 0; runs `job=4242 Jan 01 kernel: Out of memory: Killed process 991 (python)` |
| a normal job environment | exit 0; does not run `logger` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
