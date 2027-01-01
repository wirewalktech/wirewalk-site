---
layout: script
title: "Point TMPDIR at the job's scratch directory"
seo_title: "Point TMPDIR at the job's scratch directory (Slurm TaskProlog)"
description: "Export TMPDIR for every task so temporary files go to the job's private scratch directory instead of the shared /tmp."
summary: "Export TMPDIR for every task so temporary files go to the job's private scratch directory instead of the shared /tmp. Works with a Prolog that creates the directory."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskProlog in Lua"
code_language: lua
filename: "taskprolog-set-tmpdir.lua"
download: /assets/slurm-lua/taskprolog-set-tmpdir.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskprolog lua point tmpdir at the job's scratch directory", "slurm task and srun prolog and epilog", "taskprolog set tmpdir"]
related:
  - { slug: taskprolog-omp-threads, title: "Export OMP_NUM_THREADS from the task's CPU count" }
  - { slug: taskprolog-cuda-cache-path, title: "Move the CUDA and framework caches to scratch" }
  - { slug: taskprolog-job-banner, title: "Print a job banner at the top of the output" }
  - { slug: taskprolog-unset-proxy, title: "Unset proxy variables inside jobs" }
  - { slug: default-apptainer-cache-dir, title: "Point the Apptainer cache at scratch" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskprolog-set-tmpdir.lua](/assets/slurm-lua/taskprolog-set-tmpdir.lua){: .download-link} 26 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskprolog-set-tmpdir.lua
  Point TMPDIR at the job's scratch directory

  Export TMPDIR for every task so temporary files go to the job's private
  scratch directory instead of the shared /tmp. Works with a Prolog that
  creates the directory.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-set-tmpdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH_ROOT = "/local/scratch"

local job = os.getenv("SLURM_JOB_ID")
if job ~= nil and job:match("^%d+$") then
  print(string.format("export TMPDIR=%s/%s", SCRATCH_ROOT, job))
end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SCRATCH_ROOT` | `"/local/scratch"` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskProlog=/etc/slurm/taskprolog-set-tmpdir.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; prints "export TMPDIR=/local/scratch/4242" |
| no job environment | exit 0; prints nothing containing "export" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count.
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
