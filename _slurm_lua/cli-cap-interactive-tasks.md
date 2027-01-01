---
layout: script
title: "Cap task count for interactive commands"
seo_title: "Cap task count for interactive commands - Slurm cli_filter.lua"
description: "Reject large --ntasks values on salloc and on srun outside an allocation, directing the user to sbatch for work of that size."
summary: "Reject large --ntasks values on salloc and on srun outside an allocation, directing the user to sbatch for work of that size."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-cap-interactive-tasks.lua"
download: /assets/slurm-lua/cli-cap-interactive-tasks.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua cap task count for interactive commands", "slurm cli_filter: client-side validation", "cli cap interactive tasks"]
related:
  - { slug: cli-block-oversubscribe, title: "Reject --oversubscribe in the client" }
  - { slug: cli-validate-constraint-names, title: "Check --constraint feature names in the client" }
  - { slug: cli-block-exclusive-interactive, title: "Reject --exclusive on interactive commands" }
  - { slug: cli-require-mem, title: "Require a memory option in the client" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-cap-interactive-tasks.lua](/assets/slurm-lua/cli-cap-interactive-tasks.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-cap-interactive-tasks.lua
  Cap task count for interactive commands

  Reject large --ntasks values on salloc and on srun outside an allocation,
  directing the user to sbatch for work of that size.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-cap-interactive-tasks/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TASKS = 16

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "sbatch" or os.getenv("SLURM_JOB_ID") ~= nil then return slurm.SUCCESS end
  local tasks = tonumber(options["ntasks"] or "1") or 1
  if tasks > MAX_TASKS then
    return client_reject("Interactive sessions are limited to %d tasks. Submit larger runs with sbatch.", MAX_TASKS)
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
| `MAX_TASKS` | `16` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| salloc --ntasks=128 | rejected (slurm.ERROR) |
| salloc --ntasks=8 | accepted |
| sbatch --ntasks=128 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
