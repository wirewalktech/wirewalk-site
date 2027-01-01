---
layout: script
title: "Default --hint=nomultithread in the Slurm client"
seo_title: "Default --hint=nomultithread in the Slurm client"
description: "Set --hint=nomultithread as the client default so tasks get whole physical cores unless the user passes a different --hint."
summary: "Set --hint=nomultithread as the client default so tasks get whole physical cores unless the user passes a different --hint. Applied in sbatch, salloc and srun before options are parsed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-defaults
category_title: "cli_filter: client-side defaults"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-default-hint-nomultithread.lua"
download: /assets/slurm-lua/cli-default-hint-nomultithread.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua default --hint=nomultithread in the slurm client", "slurm cli_filter: client-side defaults", "cli default hint nomultithread"]
related:
  - { slug: cli-default-time, title: "Default --time in the Slurm client" }
  - { slug: cli-default-mem-per-cpu, title: "Default --mem-per-cpu in the Slurm client" }
  - { slug: cli-default-partition-from-env, title: "Take the default partition from an environment variable" }
  - { slug: cli-default-account-from-file, title: "Read the default account from a per-user file" }
  - { slug: cli-require-time, title: "Require --time in the Slurm client" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-default-hint-nomultithread.lua](/assets/slurm-lua/cli-default-hint-nomultithread.lua){: .download-link} 32 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-default-hint-nomultithread.lua
  Default --hint=nomultithread in the Slurm client

  Set --hint=nomultithread as the client default so tasks get whole physical
  cores unless the user passes a different --hint. Applied in sbatch, salloc
  and srun before options are parsed.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-hint-nomultithread/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_cli_setup_defaults(options, early_pass)
  options["hint"] = "nomultithread"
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
| sbatch; defaults pass | accepted; hint = "nomultithread" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- --hint conflicts with --cpu-bind and --ntasks-per-core; users who pass those see an error until they drop one.

{% endraw %}
