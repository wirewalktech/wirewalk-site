---
layout: script
title: "Log job ends on the compute node"
seo_title: "Log job ends on the compute node (Slurm Epilog)"
description: "Write a syslog line on the node when a job ends there. Together with the matching Prolog it brackets the job in the node's own log."
summary: "Write a syslog line on the node when a job ends there. Together with the matching Prolog it brackets the job in the node's own log."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-log-job-end.lua"
download: /assets/slurm-lua/epilog-log-job-end.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua log job ends on the compute node", "slurm epilog programs", "epilog log job end"]
related:
  - { slug: epilog-reset-gpu-settings, title: "Reset GPU compute mode and power limits after a job" }
  - { slug: epilog-unmount-fuse, title: "Unmount FUSE filesystems a job left behind" }
  - { slug: epilog-drain-on-full-disk, title: "Drain the node if local disk is full after a job" }
  - { slug: epilog-restore-cpu-governor, title: "Return the CPU governor to powersave after a job" }
  - { slug: prolog-log-job-start, title: "Log job starts on the compute node" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-log-job-end.lua](/assets/slurm-lua/epilog-log-job-end.lua){: .download-link} 35 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-log-job-end.lua
  Log job ends on the compute node

  Write a syslog line on the node when a job ends there. Together with the
  matching Prolog it brackets the job in the node's own log.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-log-job-end/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "epilog-log-job-end"  -- syslog tag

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

log("job_end job=%s user=%s node=%s", env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"), env("SLURMD_NODENAME", "?"))
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-log-job-end.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `logger -t epilog-log-job-end -- 'job_end job=4242 user=alice node=node017'` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
