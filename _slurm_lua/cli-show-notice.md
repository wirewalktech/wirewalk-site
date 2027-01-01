---
layout: script
title: "Show a site notice in the client before submit"
seo_title: "Show a site notice in the client before submit"
description: "Print the first lines of a notice file each time a user runs sbatch or salloc. Client-side, so it adds no work to the controller."
summary: "Print the first lines of a notice file each time a user runs sbatch or salloc. Client-side, so it adds no work to the controller."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-show-notice.lua"
download: /assets/slurm-lua/cli-show-notice.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua show a site notice in the client before submit", "slurm cli_filter: hints and logging", "cli show notice"]
related:
  - { slug: cli-debug-dump-options, title: "Dump client options as JSON on demand" }
  - { slug: cli-warn-gpu-without-cpus, title: "Warn about GPU jobs with a single CPU" }
  - { slug: cli-write-job-id-file, title: "Write the new job id to a file" }
  - { slug: cli-suggest-gpus-option, title: "Suggest --gpus instead of --gres=gpu" }
  - { slug: show-notice-from-file, title: "Show a site notice on every submission" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-show-notice.lua](/assets/slurm-lua/cli-show-notice.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-show-notice.lua
  Show a site notice in the client before submit

  Print the first lines of a notice file each time a user runs sbatch or
  salloc. Client-side, so it adds no work to the controller.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-show-notice/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NOTICE_FILE = "/etc/slurm/client_notice"
local MAX_LINES = 2

local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if options["type"] == "srun" then return slurm.SUCCESS end
  local fh = io.open(NOTICE_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local shown = 0
  for line in fh:lines() do
    if shown < MAX_LINES and line:match("%S") then client_note("%s", line); shown = shown + 1 end
  end
  fh:close()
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
| `NOTICE_FILE` | `"/etc/slurm/client_notice"` |  |
| `MAX_LINES` | `2` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch; /etc/slurm/client_notice contains "Maintenance 12 Jan 08:00-17:00" | accepted; message contains "Maintenance 12 Jan" |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
