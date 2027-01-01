---
layout: script
title: "Warn about GPU jobs with a single CPU"
seo_title: "Warn about GPU jobs with a single CPU - Slurm cli_filter.lua"
description: "Point out GPU requests that leave the CPU count at one. Data loading then starves the GPU, and the user sees low utilization without knowing why."
summary: "Point out GPU requests that leave the CPU count at one. Data loading then starves the GPU, and the user sees low utilization without knowing why."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-warn-gpu-without-cpus.lua"
download: /assets/slurm-lua/cli-warn-gpu-without-cpus.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua warn about gpu jobs with a single cpu", "slurm cli_filter: hints and logging", "cli warn gpu without cpus"]
related:
  - { slug: cli-write-job-id-file, title: "Write the new job id to a file" }
  - { slug: cli-suggest-gpus-option, title: "Suggest --gpus instead of --gres=gpu" }
  - { slug: cli-warn-large-request, title: "Ask users to double-check very large requests" }
  - { slug: cli-warn-no-output-dir, title: "Remind users that output directories are not created" }
  - { slug: warn-one-task-many-nodes, title: "Warn about multi-node jobs with a single task" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-warn-gpu-without-cpus.lua](/assets/slurm-lua/cli-warn-gpu-without-cpus.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-warn-gpu-without-cpus.lua
  Warn about GPU jobs with a single CPU

  Point out GPU requests that leave the CPU count at one. Data loading then
  starves the GPU, and the user sees low utilization without knowing why.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-warn-gpu-without-cpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SUGGESTED = 8

local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wants_gpu = options["gpus"] or options["gpus-per-node"] or (options["gres"] and options["gres"]:find("gpu", 1, true))
  if wants_gpu and options["cpus-per-task"] == nil and options["cpus-per-gpu"] == nil and options["ntasks"] == nil then
    client_note("You asked for GPUs but only one CPU. Most training jobs need several; try --cpus-per-gpu=%d.", SUGGESTED)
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
| `SUGGESTED` | `8` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch --gpus=1 | accepted; message contains "--cpus-per-gpu=8" |
| sbatch --gpus=1 --cpus-per-task=8 | accepted |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
