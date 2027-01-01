---
layout: script
title: "Refuse to start on nodes with stray user processes"
seo_title: "Refuse to start on nodes with stray user processes"
description: "Before an exclusive job starts, look for processes owned by ordinary users other than the job owner."
summary: "Before an exclusive job starts, look for processes owned by ordinary users other than the job owner. Leftovers from a crashed job would steal cores and distort results."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-check-foreign-processes.lua"
download: /assets/slurm-lua/prolog-check-foreign-processes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua refuse to start on nodes with stray user processes", "slurm prolog programs", "prolog check foreign processes"]
related:
  - { slug: prolog-set-cpu-governor, title: "Set the CPU governor to performance for each job" }
  - { slug: prolog-gpu-exclusive-process-mode, title: "Put a job's GPUs in exclusive-process mode" }
  - { slug: prolog-log-job-start, title: "Log job starts on the compute node" }
  - { slug: prolog-check-local-disk, title: "Check local disk space before each job" }
  - { slug: default-exclusive-user, title: "Share nodes only between one user's jobs" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-check-foreign-processes.lua](/assets/slurm-lua/prolog-check-foreign-processes.lua){: .download-link} 66 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-check-foreign-processes.lua
  Refuse to start on nodes with stray user processes

  Before an exclusive job starts, look for processes owned by ordinary users
  other than the job owner. Leftovers from a crashed job would steal cores
  and distort results.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-foreign-processes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-check-foreign-processes"  -- syslog tag
local MIN_USER_UID = 1000 -- uids below this are system accounts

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

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

if env("SLURM_JOB_EXCLUSIVE") == nil then os.exit(0) end
local owner = env("SLURM_JOB_UID", "")
local strays = {}
for line in sh("ps -eo uid=,pid=,comm="):gmatch("[^\n]+") do
  local uid, pid, comm = line:match("^%s*(%d+)%s+(%d+)%s+(%S+)")
  if uid and tonumber(uid) >= MIN_USER_UID and uid ~= owner then
    strays[#strays + 1] = pid .. ":" .. comm
  end
end
if #strays > 0 then
  log("stray processes before job %s: %s", env("SLURM_JOB_ID", "?"), table.concat(strays, " "))
  drain("prolog: stray user processes (" .. #strays .. ")")
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MIN_USER_UID` | `1000` | uids below this are system accounts |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-check-foreign-processes.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_EXCLUSIVE=1; `ps -eo` prints "0     1 systemd\n 1000  2000 python" | exit 0 |
| SLURM_JOB_EXCLUSIVE=1; `ps -eo` prints "0     1 systemd\n 1003  2000 vasp_std" | exit 1; runs `stray user processes (1)` |
| a normal job environment | exit 0; does not run `ps -eo` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
