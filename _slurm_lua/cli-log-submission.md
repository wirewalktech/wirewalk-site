---
layout: script
title: "Print the job id and a status command after submit"
seo_title: "Print the job id and a status command after submit"
description: "After a successful submission, print the job id with the exact squeue and scancel commands for it."
summary: "After a successful submission, print the job id with the exact squeue and scancel commands for it. Small, but it answers the first question every new user asks."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-log-submission.lua"
download: /assets/slurm-lua/cli-log-submission.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua print the job id and a status command after submit", "slurm cli_filter: hints and logging", "cli log submission"]
related:
  - { slug: cli-warn-pty-long-time, title: "Warn about long interactive pty sessions" }
  - { slug: cli-warn-time-as-minutes, title: "Explain bare-number --time values" }
  - { slug: cli-record-submission-history, title: "Keep a per-user history of submissions" }
  - { slug: cli-show-core-hours, title: "Show the core-hours a job could consume" }
  - { slug: warn-late-sbatch-directives, title: "Warn about #SBATCH lines after the first command" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-log-submission.lua](/assets/slurm-lua/cli-log-submission.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-log-submission.lua
  Print the job id and a status command after submit

  After a successful submission, print the job id with the exact squeue and
  scancel commands for it. Small, but it answers the first question every
  new user asks.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-log-submission/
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
  slurm.cli_store(0, options["type"])
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local kind = slurm.cli_retrieve(0)
  if kind == "sbatch" then
    client_note("Job %d submitted. Status: squeue -j %d   Cancel: scancel %d", job_id, job_id, job_id)
  end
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
| sbatch; after job 4242 is submitted | accepted; message contains "squeue -j 4242" |
| srun; after job 1234 is submitted | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
