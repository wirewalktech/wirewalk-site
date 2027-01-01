---
layout: script
title: "Reject --x11 on sbatch"
seo_title: "Reject --x11 on sbatch - Slurm cli_filter.lua"
description: "Reject X11 forwarding on batch jobs, where there is no display to forward to and the job fails at start with a cryptic message."
summary: "Reject X11 forwarding on batch jobs, where there is no display to forward to and the job fails at start with a cryptic message."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-block-x11-for-batch.lua"
download: /assets/slurm-lua/cli-block-x11-for-batch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua reject --x11 on sbatch", "slurm cli_filter: client-side validation", "cli block x11 for batch"]
related:
  - { slug: cli-block-root, title: "Refuse to submit jobs as root" }
  - { slug: cli-block-submit-from-home, title: "Refuse sbatch from the top of the home directory" }
  - { slug: cli-cap-interactive-tasks, title: "Cap task count for interactive commands" }
  - { slug: cli-block-oversubscribe, title: "Reject --oversubscribe in the client" }
  - { slug: warn-late-sbatch-directives, title: "Warn about #SBATCH lines after the first command" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-block-x11-for-batch.lua](/assets/slurm-lua/cli-block-x11-for-batch.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-block-x11-for-batch.lua
  Reject --x11 on sbatch

  Reject X11 forwarding on batch jobs, where there is no display to forward
  to and the job fails at start with a cryptic message.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-block-x11-for-batch/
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
  if options["type"] == "sbatch" and options["x11"] ~= nil then
    return client_reject("--x11 only works with salloc or srun, not sbatch.")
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
| sbatch --x11=all | rejected (slurm.ERROR) |
| srun --x11=all | accepted |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
