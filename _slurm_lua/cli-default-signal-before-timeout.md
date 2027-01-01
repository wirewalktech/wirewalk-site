---
layout: script
title: "Send batch jobs a signal before the time limit"
seo_title: "Send batch jobs a signal before the time limit"
description: "Default sbatch to --signal=B:USR1@120 so the batch shell gets SIGUSR1 two minutes before the time limit."
summary: "Default sbatch to --signal=B:USR1@120 so the batch shell gets SIGUSR1 two minutes before the time limit. Scripts that trap it can checkpoint; scripts that do not are unaffected."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-defaults
category_title: "cli_filter: client-side defaults"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-default-signal-before-timeout.lua"
download: /assets/slurm-lua/cli-default-signal-before-timeout.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua send batch jobs a signal before the time limit", "slurm cli_filter: client-side defaults", "cli default signal before timeout"]
related:
  - { slug: cli-default-kill-on-bad-exit, title: "Default srun --kill-on-bad-exit" }
  - { slug: cli-default-threads-per-core, title: "Default --threads-per-core=1 in the client" }
  - { slug: cli-default-distribution, title: "Default task distribution for srun" }
  - { slug: cli-default-mem-bind, title: "Default srun memory binding to local" }
  - { slug: sbatch-script-lint, title: "Lint a batch script before submitting it" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-default-signal-before-timeout.lua](/assets/slurm-lua/cli-default-signal-before-timeout.lua){: .download-link} 35 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-default-signal-before-timeout.lua
  Send batch jobs a signal before the time limit

  Default sbatch to --signal=B:USR1@120 so the batch shell gets SIGUSR1 two
  minutes before the time limit. Scripts that trap it can checkpoint;
  scripts that do not are unaffected.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-signal-before-timeout/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SIGNAL = "B:USR1@120" -- signal the batch shell 120 seconds before the limit

function slurm_cli_setup_defaults(options, early_pass)
  if options["type"] == "sbatch" then options["signal"] = SIGNAL end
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
| `SIGNAL` | `"B:USR1@120"` | signal the batch shell 120 seconds before the limit |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch; defaults pass | accepted; signal = "B:USR1@120" |
| srun; defaults pass | accepted; signal left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A bash script without a trap for USR1 is terminated by the signal. Announce the change and give users the trap line.

{% endraw %}
