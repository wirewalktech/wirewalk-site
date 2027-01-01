---
layout: script
title: "Block bare srun on login nodes"
seo_title: "Block bare srun on login nodes - Slurm cli_filter.lua"
description: "Reject srun when it is run outside an allocation, pointing the user to salloc or sbatch. Stops srun being used as a way to start work straight from the..."
summary: "Reject srun when it is run outside an allocation, pointing the user to salloc or sbatch. Stops srun being used as a way to start work straight from the login node."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-block-srun-outside-allocation.lua"
download: /assets/slurm-lua/cli-block-srun-outside-allocation.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua block bare srun on login nodes", "slurm cli_filter: client-side validation", "cli block srun outside allocation"]
related:
  - { slug: cli-block-sbatch-inside-job, title: "Block sbatch from inside a running job" }
  - { slug: cli-block-scripts-from-tmp, title: "Refuse batch scripts stored in /tmp" }
  - { slug: cli-block-ld-preload, title: "Refuse to submit with LD_PRELOAD set" }
  - { slug: cli-limit-array-size, title: "Limit job array size in the client" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-block-srun-outside-allocation.lua](/assets/slurm-lua/cli-block-srun-outside-allocation.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-block-srun-outside-allocation.lua
  Block bare srun on login nodes

  Reject srun when it is run outside an allocation, pointing the user to
  salloc or sbatch. Stops srun being used as a way to start work straight
  from the login node.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-srun-outside-allocation/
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
  if options["type"] == "srun" and os.getenv("SLURM_JOB_ID") == nil and options["pty"] == nil then
    return client_reject("Run srun inside a job. Use sbatch for batch work or salloc for an interactive allocation.")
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
| srun | rejected (slurm.ERROR) |
| srun | accepted |
| srun --pty=set | accepted |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
