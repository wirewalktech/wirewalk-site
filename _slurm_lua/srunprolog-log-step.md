---
layout: script
title: "Log each srun step launch on the submit host"
seo_title: "Log each srun step launch on the submit host"
description: "Write a syslog line on the host where srun runs each time a step is launched, with job and step ids. Shows how a workflow actually drives the scheduler."
summary: "Write a syslog line on the host where srun runs each time a step is launched, with job and step ids. Shows how a workflow actually drives the scheduler."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm SrunProlog in Lua"
code_language: lua
filename: "srunprolog-log-step.lua"
download: /assets/slurm-lua/srunprolog-log-step.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm srunprolog lua log each srun step launch on the submit host", "slurm task and srun prolog and epilog", "srunprolog log step"]
related:
  - { slug: taskprolog-set-tmpdir, title: "Point TMPDIR at the job's scratch directory" }
  - { slug: taskprolog-omp-threads, title: "Export OMP_NUM_THREADS from the task's CPU count" }
  - { slug: taskprolog-cuda-cache-path, title: "Move the CUDA and framework caches to scratch" }
  - { slug: taskprolog-job-banner, title: "Print a job banner at the top of the output" }
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the user on the submit host just before srun launches a step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download srunprolog-log-step.lua](/assets/slurm-lua/srunprolog-log-step.lua){: .download-link} 21 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  srunprolog-log-step.lua
  Log each srun step launch on the submit host

  Write a syslog line on the host where srun runs each time a step is
  launched, with job and step ids. Shows how a workflow actually drives the
  scheduler.

  Standalone Lua program for Slurm SrunProlog.
  It runs as the user on the submit host just before srun launches a step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/srunprolog-log-step/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


os.execute(string.format("logger -t srun-prolog 'user=%s job=%s step=%s'", (os.getenv("USER") or "?"):gsub("[^%w_%.%-]", ""),
                         (os.getenv("SLURM_JOB_ID") or "?"):gsub("[^%d]", ""), (os.getenv("SLURM_STEP_ID") or "?"):gsub("[^%d]", "")))
```

## Install

1. Copy the script to all submit hosts, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
SrunProlog=/etc/slurm/srunprolog-log-step.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| USER=alice, SLURM_STEP_ID=1 | exit 0; runs `logger -t srun-prolog 'user=alice job=4242 step=1'` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs in the user's own process, so a determined user can avoid it.

{% endraw %}
