---
layout: script
title: "Show each task's CPU binding in the job output"
seo_title: "Show each task's CPU binding in the job output"
description: "Print the CPU list each task is bound to at the top of the output when a debug variable is set."
summary: "Print the CPU list each task is bound to at the top of the output when a debug variable is set. The quickest way to answer whether binding is doing what the user thinks."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskProlog in Lua"
code_language: lua
filename: "taskprolog-print-binding.lua"
download: /assets/slurm-lua/taskprolog-print-binding.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskprolog lua show each task's cpu binding in the job output", "slurm task and srun prolog and epilog", "taskprolog print binding"]
related:
  - { slug: taskepilog-clean-task-files, title: "Remove per-task temporary files after each task" }
  - { slug: srunprolog-log-step, title: "Log each srun step launch on the submit host" }
  - { slug: taskprolog-set-tmpdir, title: "Point TMPDIR at the job's scratch directory" }
  - { slug: taskprolog-omp-threads, title: "Export OMP_NUM_THREADS from the task's CPU count" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskprolog-print-binding.lua](/assets/slurm-lua/taskprolog-print-binding.lua){: .download-link} 32 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskprolog-print-binding.lua
  Show each task's CPU binding in the job output

  Print the CPU list each task is bound to at the top of the output when a
  debug variable is set. The quickest way to answer whether binding is doing
  what the user thinks.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-print-binding/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SWITCH = "SHOW_BINDING" -- users opt in with: export SHOW_BINDING=1

if os.getenv(SWITCH) ~= "1" then return end
local fh = io.open("/proc/self/status", "r")
if fh == nil then return end
for line in fh:lines() do
  local cpus = line:match("^Cpus_allowed_list:%s*(%S+)")
  if cpus then
    print(string.format("print task %s on %s bound to CPUs %s", os.getenv("SLURM_PROCID") or "?", os.getenv("SLURMD_NODENAME") or "?", cpus))
  end
end
fh:close()
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SWITCH` | `"SHOW_BINDING"` | users opt in with: export SHOW_BINDING=1 |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskProlog=/etc/slurm/taskprolog-print-binding.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SHOW_BINDING=1, SLURM_PROCID=2; /proc/self/status contains "Name:	lua\nCpus_allowed_list:	8-11" | exit 0; prints "print task 2 on node017 bound to CPUs 8-11" |
| no job environment | exit 0; prints nothing containing "print" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count.
- Needs a Lua interpreter (5.1 or later) on every compute node.
- Reports the affinity of the TaskProlog process itself, which slurmstepd has already bound like the task. Verify on your configuration with a known layout.

{% endraw %}
