---
layout: script
title: "Default --gres-flags=enforce-binding in the client"
seo_title: "Default --gres-flags=enforce-binding in the client"
description: "Make enforce-binding the client default so GPU jobs get CPUs on the same socket as their GPUs unless the user explicitly asks for disable-binding."
summary: "Make enforce-binding the client default so GPU jobs get CPUs on the same socket as their GPUs unless the user explicitly asks for disable-binding."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-defaults
category_title: "cli_filter: client-side defaults"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-default-gres-flags.lua"
download: /assets/slurm-lua/cli-default-gres-flags.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua default --gres-flags=enforce-binding in the client", "slurm cli_filter: client-side defaults", "cli default gres flags"]
related:
  - { slug: cli-default-cpu-bind, title: "Default srun CPU binding to cores" }
  - { slug: cli-default-mpi-type, title: "Default srun --mpi plugin" }
  - { slug: cli-default-signal-before-timeout, title: "Send batch jobs a signal before the time limit" }
  - { slug: cli-default-kill-on-bad-exit, title: "Default srun --kill-on-bad-exit" }
  - { slug: enforce-gres-binding, title: "Turn on --gres-flags=enforce-binding for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-default-gres-flags.lua](/assets/slurm-lua/cli-default-gres-flags.lua){: .download-link} 31 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-default-gres-flags.lua
  Default --gres-flags=enforce-binding in the client

  Make enforce-binding the client default so GPU jobs get CPUs on the same
  socket as their GPUs unless the user explicitly asks for disable-binding.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-gres-flags/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_cli_setup_defaults(options, early_pass)
  options["gres-flags"] = "enforce-binding"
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

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch; defaults pass | accepted; gres-flags = "enforce-binding" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
