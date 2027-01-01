---
layout: script
title: "Require a partition when requesting GPUs"
seo_title: "Require a partition when requesting GPUs (cli_filter.lua)"
description: "Catch GPU requests that name no partition, in the client, and tell the user which partition has GPUs."
summary: "Catch GPU requests that name no partition, in the client, and tell the user which partition has GPUs."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-require-partition-for-gpus.lua"
download: /assets/slurm-lua/cli-require-partition-for-gpus.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua require a partition when requesting gpus", "slurm cli_filter: client-side validation", "cli require partition for gpus"]
related:
  - { slug: cli-block-srun-outside-allocation, title: "Block bare srun on login nodes" }
  - { slug: cli-block-sbatch-inside-job, title: "Block sbatch from inside a running job" }
  - { slug: cli-block-scripts-from-tmp, title: "Refuse batch scripts stored in /tmp" }
  - { slug: cli-block-ld-preload, title: "Refuse to submit with LD_PRELOAD set" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-require-partition-for-gpus.lua](/assets/slurm-lua/cli-require-partition-for-gpus.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-require-partition-for-gpus.lua
  Require a partition when requesting GPUs

  Catch GPU requests that name no partition, in the client, and tell the
  user which partition has GPUs.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-require-partition-for-gpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITION = "gpu"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wants_gpu = options["gpus"] or options["gpus-per-node"] or options["gpus-per-task"] or
                    (options["gres"] and options["gres"]:find("gpu", 1, true))
  if wants_gpu and options["partition"] == nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("GPU jobs must name a GPU partition, for example -p %s.", GPU_PARTITION)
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
| `GPU_PARTITION` | `"gpu"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch --gpus=2 | rejected (slurm.ERROR) |
| sbatch --gres=gpu:a100:1 | rejected (slurm.ERROR) |
| sbatch --gpus=2 --partition=gpu | accepted |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
