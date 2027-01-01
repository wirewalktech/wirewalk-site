---
layout: script
title: "Warn about long interactive pty sessions"
seo_title: "Warn about long interactive pty sessions (cli_filter.lua)"
description: "Print advice when srun --pty is combined with a time limit over an hour. Long terminal sessions are fragile; a dropped connection kills the work."
summary: "Print advice when srun --pty is combined with a time limit over an hour. Long terminal sessions are fragile; a dropped connection kills the work."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-warn-pty-long-time.lua"
download: /assets/slurm-lua/cli-warn-pty-long-time.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua warn about long interactive pty sessions", "slurm cli_filter: hints and logging", "cli warn pty long time"]
related:
  - { slug: cli-warn-time-as-minutes, title: "Explain bare-number --time values" }
  - { slug: cli-record-submission-history, title: "Keep a per-user history of submissions" }
  - { slug: cli-show-core-hours, title: "Show the core-hours a job could consume" }
  - { slug: cli-show-notice, title: "Show a site notice in the client before submit" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-warn-pty-long-time.lua](/assets/slurm-lua/cli-warn-pty-long-time.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-warn-pty-long-time.lua
  Warn about long interactive pty sessions

  Print advice when srun --pty is combined with a time limit over an hour.
  Long terminal sessions are fragile; a dropped connection kills the work.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-pty-long-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MINUTES = 60

local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "srun" and options["pty"] ~= nil and options["time"] ~= nil then
    local minutes = slurm.time_str2mins(options["time"])
    if minutes ~= slurm.NO_VAL and minutes > MAX_MINUTES then
      client_note("Interactive shells longer than %d minutes are fragile. Use sbatch, or run inside tmux on the login node.", MAX_MINUTES)
    end
  end
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_MINUTES` | `60` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| srun --pty=set --time=8:00:00 | accepted; message contains "fragile" |
| srun --pty=set --time=30 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
