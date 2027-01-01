---
layout: script
title: "Require --time in the Slurm client"
seo_title: "Require --time in the Slurm client (cli_filter.lua)"
description: "Stop sbatch, salloc and srun in the user's terminal when no time limit was given, before the request reaches the controller."
summary: "Stop sbatch, salloc and srun in the user's terminal when no time limit was given, before the request reaches the controller."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-require-time.lua"
download: /assets/slurm-lua/cli-require-time.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua require --time in the slurm client", "slurm cli_filter: client-side validation", "cli require time"]
related:
  - { slug: cli-require-account, title: "Require --account in the Slurm client" }
  - { slug: cli-block-wrap, title: "Block sbatch --wrap in the client" }
  - { slug: cli-require-partition-for-gpus, title: "Require a partition when requesting GPUs" }
  - { slug: cli-block-srun-outside-allocation, title: "Block bare srun on login nodes" }
  - { slug: cli-default-time, title: "Default --time in the Slurm client" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-require-time.lua](/assets/slurm-lua/cli-require-time.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-require-time.lua
  Require --time in the Slurm client

  Stop sbatch, salloc and srun in the user's terminal when no time limit was
  given, before the request reaches the controller.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-require-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["time"] == nil and os.getenv("SLURM_JOB_ID") == nil then
    return client_reject("No time limit given. Add --time=HH:MM:SS.")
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
| sbatch | rejected (slurm.ERROR) |
| sbatch --time=30 | accepted |
| srun | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- cli_filter can be bypassed by a user with their own Slurm build. Enforce the same rule in job_submit if it matters.

{% endraw %}
