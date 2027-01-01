---
layout: script
title: "Default srun CPU binding to cores"
seo_title: "Default srun CPU binding to cores - Slurm cli_filter.lua"
description: "Set --cpu-bind=cores as the srun default, for clusters whose TaskPluginParam leaves binding off and whose users then wonder why MPI ranks wander between..."
summary: "Set --cpu-bind=cores as the srun default, for clusters whose TaskPluginParam leaves binding off and whose users then wonder why MPI ranks wander between cores."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-defaults
category_title: "cli_filter: client-side defaults"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-default-cpu-bind.lua"
download: /assets/slurm-lua/cli-default-cpu-bind.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua default srun cpu binding to cores", "slurm cli_filter: client-side defaults", "cli default cpu bind"]
related:
  - { slug: cli-default-mpi-type, title: "Default srun --mpi plugin" }
  - { slug: cli-default-signal-before-timeout, title: "Send batch jobs a signal before the time limit" }
  - { slug: cli-default-kill-on-bad-exit, title: "Default srun --kill-on-bad-exit" }
  - { slug: cli-default-threads-per-core, title: "Default --threads-per-core=1 in the client" }
  - { slug: round-cpus-to-whole-cores, title: "Round CPUs per task up to whole cores" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-default-cpu-bind.lua](/assets/slurm-lua/cli-default-cpu-bind.lua){: .download-link} 35 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-default-cpu-bind.lua
  Default srun CPU binding to cores

  Set --cpu-bind=cores as the srun default, for clusters whose
  TaskPluginParam leaves binding off and whose users then wonder why MPI
  ranks wander between cores.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-cpu-bind/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BINDING = "cores"

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "srun" then options["cpu-bind"] = BINDING end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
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
| `BINDING` | `"cores"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| srun; defaults pass | accepted; cpu-bind = "cores" |
| sbatch; defaults pass | accepted; cpu-bind left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
