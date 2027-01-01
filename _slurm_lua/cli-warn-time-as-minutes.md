---
layout: script
title: "Explain bare-number --time values"
seo_title: "Explain bare-number --time values - Slurm cli_filter.lua"
description: "When --time is a bare number, tell the user it was read as minutes and show the equivalent in days and hours."
summary: "When --time is a bare number, tell the user it was read as minutes and show the equivalent in days and hours. --time=24 meaning 24 minutes is a classic surprise."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-warn-time-as-minutes.lua"
download: /assets/slurm-lua/cli-warn-time-as-minutes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua explain bare-number --time values", "slurm cli_filter: hints and logging", "cli warn time as minutes"]
related:
  - { slug: cli-record-submission-history, title: "Keep a per-user history of submissions" }
  - { slug: cli-show-core-hours, title: "Show the core-hours a job could consume" }
  - { slug: cli-show-notice, title: "Show a site notice in the client before submit" }
  - { slug: cli-debug-dump-options, title: "Dump client options as JSON on demand" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-warn-time-as-minutes.lua](/assets/slurm-lua/cli-warn-time-as-minutes.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-warn-time-as-minutes.lua
  Explain bare-number --time values

  When --time is a bare number, tell the user it was read as minutes and
  show the equivalent in days and hours. --time=24 meaning 24 minutes is a
  classic surprise.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-time-as-minutes/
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
  local value = options["time"]
  if value ~= nil and value:match("^%d+$") and tonumber(value) > 0 then
    local minutes = tonumber(value)
    client_note("--time=%s is read as %d minutes (%d h %02d min). Use HH:MM:SS or D-HH:MM for other units.",
                value, minutes, math.floor(minutes / 60), minutes % 60)
  end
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
| sbatch --time=24 | accepted; message contains "24 minutes (0 h 24 min)" |
| sbatch --time=24:00:00 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
