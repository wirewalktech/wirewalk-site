---
layout: script
title: "Export a SCRATCH variable for each job"
seo_title: "Export a SCRATCH variable for each job (Slurm TaskProlog)"
description: "Export SCRATCH and JOB_SCRATCH pointing at the user's shared scratch space and a per-job subdirectory, so scripts can be written without hard-coded paths."
summary: "Export SCRATCH and JOB_SCRATCH pointing at the user's shared scratch space and a per-job subdirectory, so scripts can be written without hard-coded paths."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskProlog in Lua"
code_language: lua
filename: "taskprolog-scratch-variable.lua"
download: /assets/slurm-lua/taskprolog-scratch-variable.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskprolog lua export a scratch variable for each job", "slurm task and srun prolog and epilog", "taskprolog scratch variable"]
related:
  - { slug: taskprolog-print-binding, title: "Show each task's CPU binding in the job output" }
  - { slug: taskepilog-clean-task-files, title: "Remove per-task temporary files after each task" }
  - { slug: srunprolog-log-step, title: "Log each srun step launch on the submit host" }
  - { slug: taskprolog-set-tmpdir, title: "Point TMPDIR at the job's scratch directory" }
  - { slug: require-workdir-on-scratch, title: "Require jobs to run from scratch or project space" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskprolog-scratch-variable.lua](/assets/slurm-lua/taskprolog-scratch-variable.lua){: .download-link} 26 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskprolog-scratch-variable.lua
  Export a SCRATCH variable for each job

  Export SCRATCH and JOB_SCRATCH pointing at the user's shared scratch space
  and a per-job subdirectory, so scripts can be written without hard-coded
  paths.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-scratch-variable/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/scratch"

local user, job = os.getenv("USER") or os.getenv("SLURM_JOB_USER"), os.getenv("SLURM_JOB_ID")
if user == nil or job == nil or not user:match("^[%w_%.%-]+$") or not job:match("^%d+$") then return end
print(string.format("export SCRATCH=%s/%s", ROOT, user))
print(string.format("export JOB_SCRATCH=%s/%s/%s", ROOT, user, job))
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ROOT` | `"/scratch"` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskProlog=/etc/slurm/taskprolog-scratch-variable.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| USER=alice | exit 0; prints "export JOB_SCRATCH=/scratch/alice/4242" |
| USER=alice | exit 0; prints nothing containing "export" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count.
- Needs a Lua interpreter (5.1 or later) on every compute node.
- The script exports the path but does not create it. Create JOB_SCRATCH in a prolog or in the job script.

{% endraw %}
