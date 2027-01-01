---
layout: script
title: "Drop the page cache before each job"
seo_title: "Drop the page cache before each job (Slurm Prolog)"
description: "Flush the page cache, dentries and inodes before a job starts on a whole-node allocation, so timings do not depend on what the previous job left in memory."
summary: "Flush the page cache, dentries and inodes before a job starts on a whole-node allocation, so timings do not depend on what the previous job left in memory."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-drop-caches.lua"
download: /assets/slurm-lua/prolog-drop-caches.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua drop the page cache before each job", "slurm prolog programs", "prolog drop caches"]
related:
  - { slug: prolog-check-free-memory, title: "Check available memory before each job" }
  - { slug: prolog-check-foreign-processes, title: "Refuse to start on nodes with stray user processes" }
  - { slug: prolog-set-cpu-governor, title: "Set the CPU governor to performance for each job" }
  - { slug: prolog-gpu-exclusive-process-mode, title: "Put a job's GPUs in exclusive-process mode" }
  - { slug: epilog-drop-caches, title: "Drop the page cache after each exclusive job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-drop-caches.lua](/assets/slurm-lua/prolog-drop-caches.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-drop-caches.lua
  Drop the page cache before each job

  Flush the page cache, dentries and inodes before a job starts on a
  whole-node allocation, so timings do not depend on what the previous job
  left in memory.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-drop-caches/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ONLY_EXCLUSIVE = true -- skip nodes that other jobs are sharing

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

if env("SLURM_JOB_EXCLUSIVE") == nil and ONLY_EXCLUSIVE then os.exit(0) end
run("sync")
local fh = io.open("/proc/sys/vm/drop_caches", "w")
if fh ~= nil then
  fh:write("3\n")
  fh:close()
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ONLY_EXCLUSIVE` | `true` | skip nodes that other jobs are sharing |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-drop-caches.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_EXCLUSIVE=1 | exit 0; runs `sync`; writes "3" to /proc/sys/vm/drop_caches |
| a normal job environment | exit 0; does not run `sync` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.
- Dropping caches on a shared node slows the jobs already running there, which is why the default only acts on exclusive jobs.

{% endraw %}
