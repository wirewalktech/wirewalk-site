---
layout: script
title: "Print a job banner at the top of the output"
seo_title: "Print a job banner at the top of the output (Slurm TaskProlog)"
description: "Print a short header into the job's output from the first task of the batch step: job id, nodes, CPUs and start time."
summary: "Print a short header into the job's output from the first task of the batch step: job id, nodes, CPUs and start time. Every log then records where and when it ran."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskProlog in Lua"
code_language: lua
filename: "taskprolog-job-banner.lua"
download: /assets/slurm-lua/taskprolog-job-banner.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskprolog lua print a job banner at the top of the output", "slurm task and srun prolog and epilog", "taskprolog job banner"]
related:
  - { slug: taskprolog-unset-proxy, title: "Unset proxy variables inside jobs" }
  - { slug: taskprolog-scratch-variable, title: "Export a SCRATCH variable for each job" }
  - { slug: taskprolog-print-binding, title: "Show each task's CPU binding in the job output" }
  - { slug: taskepilog-clean-task-files, title: "Remove per-task temporary files after each task" }
  - { slug: block-output-prefixes, title: "Block job output on forbidden filesystems" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskprolog-job-banner.lua](/assets/slurm-lua/taskprolog-job-banner.lua){: .download-link} 22 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskprolog-job-banner.lua
  Print a job banner at the top of the output

  Print a short header into the job's output from the first task of the
  batch step: job id, nodes, CPUs and start time. Every log then records
  where and when it ran.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-job-banner/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


if os.getenv("SLURM_PROCID") ~= "0" or os.getenv("SLURM_STEP_ID") ~= nil and os.getenv("SLURM_STEP_ID") ~= "0" then return end
print(string.format("print ==== job %s on %s, %s task(s), started %s ====", os.getenv("SLURM_JOB_ID") or "?",
                    os.getenv("SLURM_JOB_NODELIST") or "?", os.getenv("SLURM_NTASKS") or "1", os.date("%Y-%m-%d %H:%M:%S")))
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskProlog=/etc/slurm/taskprolog-job-banner.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_PROCID=0, SLURM_JOB_NODELIST=node017, SLURM_NTASKS=4 | exit 0; prints "print ==== job 4242 on node017, 4 task(s), started 2027-01-01 16:00:00 ====" |
| SLURM_PROCID=3 | exit 0; prints nothing containing "print" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count.
- Needs a Lua interpreter (5.1 or later) on every compute node.
- Lines that start with 'print ' are written to the task's standard output by slurmstepd.

{% endraw %}
