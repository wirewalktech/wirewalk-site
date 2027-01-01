---
layout: script
title: "Refuse to submit jobs as root"
seo_title: "Refuse to submit jobs as root - Slurm cli_filter.lua"
description: "Stop sbatch, salloc and srun when the calling user is root, unless an override variable is set."
summary: "Stop sbatch, salloc and srun when the calling user is root, unless an override variable is set. Saves administrators from launching test jobs with full privileges by habit."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-block-root.lua"
download: /assets/slurm-lua/cli-block-root.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua refuse to submit jobs as root", "slurm cli_filter: client-side validation", "cli block root"]
related:
  - { slug: cli-block-submit-from-home, title: "Refuse sbatch from the top of the home directory" }
  - { slug: cli-cap-interactive-tasks, title: "Cap task count for interactive commands" }
  - { slug: cli-block-oversubscribe, title: "Reject --oversubscribe in the client" }
  - { slug: cli-validate-constraint-names, title: "Check --constraint feature names in the client" }
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-block-root.lua](/assets/slurm-lua/cli-block-root.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-block-root.lua
  Refuse to submit jobs as root

  Stop sbatch, salloc and srun when the calling user is root, unless an
  override variable is set. Saves administrators from launching test jobs
  with full privileges by habit.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-root/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local OVERRIDE = "SLURM_ALLOW_ROOT"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if os.getenv("USER") == "root" and os.getenv(OVERRIDE) ~= "1" then
    return client_reject("You are root. Submit as yourself, or set %s=1 if you mean it.", OVERRIDE)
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
| `OVERRIDE` | `"SLURM_ALLOW_ROOT"` |  |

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
| sbatch | accepted |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
