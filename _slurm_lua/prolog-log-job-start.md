---
layout: script
title: "Log job starts on the compute node"
seo_title: "Log job starts on the compute node (Slurm Prolog)"
description: "Write a syslog line on the node when a job starts there, with user, job id and allocated GPUs."
summary: "Write a syslog line on the node when a job starts there, with user, job id and allocated GPUs. Lines up node-side events such as OOM kills and hardware errors with the job that was running."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-log-job-start.lua"
download: /assets/slurm-lua/prolog-log-job-start.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua log job starts on the compute node", "slurm prolog programs", "prolog log job start"]
related:
  - { slug: prolog-check-local-disk, title: "Check local disk space before each job" }
  - { slug: prolog-check-time-sync, title: "Check clock synchronization before each job" }
  - { slug: prolog-check-ib-link, title: "Check the InfiniBand link before each job" }
  - { slug: prolog-create-job-scratch, title: "Create a per-job scratch directory in the Prolog" }
  - { slug: epilog-log-job-end, title: "Log job ends on the compute node" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-log-job-start.lua](/assets/slurm-lua/prolog-log-job-start.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-log-job-start.lua
  Log job starts on the compute node

  Write a syslog line on the node when a job starts there, with user, job id
  and allocated GPUs. Lines up node-side events such as OOM kills and
  hardware errors with the job that was running.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-log-job-start/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-log-job-start"  -- syslog tag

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

log("job_start job=%s user=%s uid=%s gpus=%s node=%s", env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"),
    env("SLURM_JOB_UID", "?"), env("SLURM_JOB_GPUS", "none"), env("SLURMD_NODENAME", "?"))
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-log-job-start.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_GPUS=0 | exit 0; runs `logger -t prolog-log-job-start -- 'job_start job=4242 user=alice uid=1000 gpu…` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
