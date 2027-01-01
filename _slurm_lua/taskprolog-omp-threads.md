---
layout: script
title: "Export OMP_NUM_THREADS from the task's CPU count"
seo_title: "Export OMP_NUM_THREADS from the task's CPU count"
description: "Set OMP_NUM_THREADS to the CPUs allocated to each task when the user has not set it, so threaded programs match their allocation by default."
summary: "Set OMP_NUM_THREADS to the CPUs allocated to each task when the user has not set it, so threaded programs match their allocation by default."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskProlog in Lua"
code_language: lua
filename: "taskprolog-omp-threads.lua"
download: /assets/slurm-lua/taskprolog-omp-threads.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskprolog lua export omp_num_threads from the task's cpu count", "slurm task and srun prolog and epilog", "taskprolog omp threads"]
related:
  - { slug: taskprolog-cuda-cache-path, title: "Move the CUDA and framework caches to scratch" }
  - { slug: taskprolog-job-banner, title: "Print a job banner at the top of the output" }
  - { slug: taskprolog-unset-proxy, title: "Unset proxy variables inside jobs" }
  - { slug: taskprolog-scratch-variable, title: "Export a SCRATCH variable for each job" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskprolog-omp-threads.lua](/assets/slurm-lua/taskprolog-omp-threads.lua){: .download-link} 22 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskprolog-omp-threads.lua
  Export OMP_NUM_THREADS from the task's CPU count

  Set OMP_NUM_THREADS to the CPUs allocated to each task when the user has
  not set it, so threaded programs match their allocation by default.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-omp-threads/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


if os.getenv("OMP_NUM_THREADS") == nil then
  local cpus = tonumber(os.getenv("SLURM_CPUS_PER_TASK") or "") or 1
  print(string.format("export OMP_NUM_THREADS=%d", cpus))
end
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskProlog=/etc/slurm/taskprolog-omp-threads.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_CPUS_PER_TASK=8 | exit 0; prints "export OMP_NUM_THREADS=8" |
| no job environment | exit 0; prints "export OMP_NUM_THREADS=1" |
| OMP_NUM_THREADS=2, SLURM_CPUS_PER_TASK=8 | exit 0; prints nothing containing "export" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count.
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
