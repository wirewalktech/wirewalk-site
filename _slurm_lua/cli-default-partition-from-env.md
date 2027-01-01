---
layout: script
title: "Take the default partition from an environment variable"
seo_title: "Take the default partition from an environment variable"
description: "Use a site environment variable as the default partition, so login nodes or module files can steer users to different partitions without editing slurm.conf."
summary: "Use a site environment variable as the default partition, so login nodes or module files can steer users to different partitions without editing slurm.conf."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-defaults
category_title: "cli_filter: client-side defaults"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-default-partition-from-env.lua"
download: /assets/slurm-lua/cli-default-partition-from-env.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua take the default partition from an environment variable", "slurm cli_filter: client-side defaults", "cli default partition from env"]
related:
  - { slug: cli-default-account-from-file, title: "Read the default account from a per-user file" }
  - { slug: cli-default-output-pattern, title: "Default sbatch output file name pattern" }
  - { slug: cli-default-gres-flags, title: "Default --gres-flags=enforce-binding in the client" }
  - { slug: cli-default-cpu-bind, title: "Default srun CPU binding to cores" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-default-partition-from-env.lua](/assets/slurm-lua/cli-default-partition-from-env.lua){: .download-link} 36 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-default-partition-from-env.lua
  Take the default partition from an environment variable

  Use a site environment variable as the default partition, so login nodes
  or module files can steer users to different partitions without editing
  slurm.conf.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-partition-from-env/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ENV_NAME = "HPC_DEFAULT_PARTITION"

function slurm_cli_setup_defaults(options, early_pass)
  local wanted = os.getenv(ENV_NAME)
  if wanted ~= nil and wanted ~= "" then options["partition"] = wanted end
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
| `ENV_NAME` | `"HPC_DEFAULT_PARTITION"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch; defaults pass | accepted; partition = "gpu" |
| sbatch; defaults pass | accepted; partition left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
