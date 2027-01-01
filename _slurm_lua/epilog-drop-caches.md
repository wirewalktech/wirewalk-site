---
layout: script
title: "Drop the page cache after each exclusive job"
seo_title: "Drop the page cache after each exclusive job (Slurm Epilog)"
description: "Flush the page cache after a whole-node job ends, so the next job starts with memory and NUMA balance in a known state."
summary: "Flush the page cache after a whole-node job ends, so the next job starts with memory and NUMA balance in a known state."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-drop-caches.lua"
download: /assets/slurm-lua/epilog-drop-caches.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua drop the page cache after each exclusive job", "slurm epilog programs", "epilog drop caches"]
related:
  - { slug: epilog-gpu-leftover-check, title: "Find GPU processes left behind after a job" }
  - { slug: epilog-log-oom-kills, title: "Record kernel OOM kills that happened during a job" }
  - { slug: epilog-log-job-end, title: "Log job ends on the compute node" }
  - { slug: epilog-reset-gpu-settings, title: "Reset GPU compute mode and power limits after a job" }
  - { slug: prolog-drop-caches, title: "Drop the page cache before each job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-drop-caches.lua](/assets/slurm-lua/epilog-drop-caches.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-drop-caches.lua
  Drop the page cache after each exclusive job

  Flush the page cache after a whole-node job ends, so the next job starts
  with memory and NUMA balance in a known state.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-drop-caches/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

if env("SLURM_JOB_EXCLUSIVE") == nil then os.exit(0) end
run("sync")
local fh = io.open("/proc/sys/vm/drop_caches", "w")
if fh ~= nil then
  fh:write("3\n")
  fh:close()
end
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-drop-caches.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_EXCLUSIVE=1 | exit 0; writes "3" to /proc/sys/vm/drop_caches |
| a normal job environment | exit 0; does not run `sync` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- An Epilog that exits non-zero drains the node. Keep clean-up steps tolerant of things that are already gone.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
