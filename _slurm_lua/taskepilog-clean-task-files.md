---
layout: script
title: "Remove per-task temporary files after each task"
seo_title: "Remove per-task temporary files after each task"
description: "Delete temporary files a task created under a per-task name in the job's scratch directory when the task ends, so long multi-step jobs do not accumulate them."
summary: "Delete temporary files a task created under a per-task name in the job's scratch directory when the task ends, so long multi-step jobs do not accumulate them."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskEpilog in Lua"
code_language: lua
filename: "taskepilog-clean-task-files.lua"
download: /assets/slurm-lua/taskepilog-clean-task-files.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskepilog lua remove per-task temporary files after each task", "slurm task and srun prolog and epilog", "taskepilog clean task files"]
related:
  - { slug: srunprolog-log-step, title: "Log each srun step launch on the submit host" }
  - { slug: taskprolog-set-tmpdir, title: "Point TMPDIR at the job's scratch directory" }
  - { slug: taskprolog-omp-threads, title: "Export OMP_NUM_THREADS from the task's CPU count" }
  - { slug: taskprolog-cuda-cache-path, title: "Move the CUDA and framework caches to scratch" }
  - { slug: epilog-clean-tmp, title: "Remove a user's files from /tmp after their last job" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user after every task. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskepilog-clean-task-files.lua](/assets/slurm-lua/taskepilog-clean-task-files.lua){: .download-link} 26 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskepilog-clean-task-files.lua
  Remove per-task temporary files after each task

  Delete temporary files a task created under a per-task name in the job's
  scratch directory when the task ends, so long multi-step jobs do not
  accumulate them.

  Standalone Lua program for Slurm TaskEpilog.
  It runs as the job user after every task.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskepilog-clean-task-files/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH_ROOT = "/local/scratch" -- only paths under this are ever removed

local tmp, job, task = os.getenv("TMPDIR"), os.getenv("SLURM_JOB_ID"), os.getenv("SLURM_PROCID")
if tmp == nil or job == nil or task == nil or not task:match("^%d+$") then return end
if tmp:sub(1, #SCRATCH_ROOT + 1) ~= SCRATCH_ROOT .. "/" or tmp:find("..", 1, true) or tmp:find("'", 1, true) then return end
os.execute(string.format("rm -rf -- '%s/task.%s'", tmp, task))
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SCRATCH_ROOT` | `"/local/scratch"` | only paths under this are ever removed |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskEpilog=/etc/slurm/taskepilog-clean-task-files.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| TMPDIR=/local/scratch/4242, SLURM_PROCID=3 | exit 0; runs `rm -rf -- '/local/scratch/4242/task.3'` |
| TMPDIR=/home/alice, SLURM_PROCID=3 | exit 0; does not run `rm -rf` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs as the job user, so it can only remove what the user could.
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
