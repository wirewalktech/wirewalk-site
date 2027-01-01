---
layout: script
title: "Short default time for salloc and srun"
seo_title: "Short default time for salloc and srun - Slurm cli_filter.lua"
description: "Give interactive commands a short default time limit while leaving sbatch to the partition default."
summary: "Give interactive commands a short default time limit while leaving sbatch to the partition default. Done on the client, so the limit shows up in the user's own -v output."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-defaults
category_title: "cli_filter: client-side defaults"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-default-interactive-time.lua"
download: /assets/slurm-lua/cli-default-interactive-time.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua short default time for salloc and srun", "slurm cli_filter: client-side defaults", "cli default interactive time"]
related:
  - { slug: cli-default-qos-by-login-host, title: "Default QOS from the login host name" }
  - { slug: cli-default-hint-nomultithread, title: "Default --hint=nomultithread in the Slurm client" }
  - { slug: cli-default-time, title: "Default --time in the Slurm client" }
  - { slug: cli-default-mem-per-cpu, title: "Default --mem-per-cpu in the Slurm client" }
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-default-interactive-time.lua](/assets/slurm-lua/cli-default-interactive-time.lua){: .download-link} 35 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-default-interactive-time.lua
  Short default time for salloc and srun

  Give interactive commands a short default time limit while leaving sbatch
  to the partition default. Done on the client, so the limit shows up in the
  user's own -v output.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-interactive-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local INTERACTIVE_TIME = "01:00:00"

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "salloc" or options["type"] == "srun" then options["time"] = INTERACTIVE_TIME end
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
| `INTERACTIVE_TIME` | `"01:00:00"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| salloc; defaults pass | accepted; time = "01:00:00" |
| sbatch; defaults pass | accepted; time left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
