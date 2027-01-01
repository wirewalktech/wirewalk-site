---
layout: script
title: "Show the core-hours a job could consume"
seo_title: "Show the core-hours a job could consume - Slurm cli_filter.lua"
description: "Before submitting, print the maximum core-hours the request could use, from tasks, CPUs per task and time limit."
summary: "Before submitting, print the maximum core-hours the request could use, from tasks, CPUs per task and time limit. Makes the cost of a request visible while it can still be changed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-show-core-hours.lua"
download: /assets/slurm-lua/cli-show-core-hours.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua show the core-hours a job could consume", "slurm cli_filter: hints and logging", "cli show core hours"]
related:
  - { slug: cli-show-notice, title: "Show a site notice in the client before submit" }
  - { slug: cli-debug-dump-options, title: "Dump client options as JSON on demand" }
  - { slug: cli-warn-gpu-without-cpus, title: "Warn about GPU jobs with a single CPU" }
  - { slug: cli-write-job-id-file, title: "Write the new job id to a file" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-show-core-hours.lua](/assets/slurm-lua/cli-show-core-hours.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-show-core-hours.lua
  Show the core-hours a job could consume

  Before submitting, print the maximum core-hours the request could use,
  from tasks, CPUs per task and time limit. Makes the cost of a request
  visible while it can still be changed.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-show-core-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["time"] == nil or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local minutes = slurm.time_str2mins(options["time"])
  if minutes == slurm.NO_VAL or minutes == slurm.INFINITE then return slurm.SUCCESS end
  local cpus = (tonumber(options["ntasks"] or "1") or 1) * (tonumber(options["cpus-per-task"] or "1") or 1)
  client_note("This request can use up to %.0f core-hours (%d CPUs x %s).", cpus * minutes / 60, cpus, options["time"])
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch --time=2:00:00 --ntasks=64 --cpus-per-task=2 | accepted; message contains "256 core-hours (128 CPUs" |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
