---
layout: script
title: "Keep a per-user history of submissions"
seo_title: "Keep a per-user history of submissions - Slurm cli_filter.lua"
description: "Append each submission to a history file in the user's home directory: time, job id, command type, directory and script."
summary: "Append each submission to a history file in the user's home directory: time, job id, command type, directory and script. Answers the question of where a job was submitted from."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-record-submission-history.lua"
download: /assets/slurm-lua/cli-record-submission-history.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua keep a per-user history of submissions", "slurm cli_filter: hints and logging", "cli record submission history"]
related:
  - { slug: cli-show-core-hours, title: "Show the core-hours a job could consume" }
  - { slug: cli-show-notice, title: "Show a site notice in the client before submit" }
  - { slug: cli-debug-dump-options, title: "Dump client options as JSON on demand" }
  - { slug: cli-warn-gpu-without-cpus, title: "Warn about GPU jobs with a single CPU" }
  - { slug: rate-limit-submissions, title: "Rate-limit job submissions per user" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-record-submission-history.lua](/assets/slurm-lua/cli-record-submission-history.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-record-submission-history.lua
  Keep a per-user history of submissions

  Append each submission to a history file in the user's home directory:
  time, job id, command type, directory and script. Answers the question of
  where a job was submitted from.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-record-submission-history/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HISTORY_FILE = ".slurm_history"

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local script = options.argv and options.argv[1] or ""
  slurm.cli_store(0, string.format("%s\t%s\t%s", options["type"], os.getenv("PWD") or "?", script))
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local home, saved = os.getenv("HOME"), slurm.cli_retrieve(0)
  if home == nil or saved == nil then return slurm.SUCCESS end
  local fh = io.open(home .. "/" .. HISTORY_FILE, "a")
  if fh ~= nil then
    fh:write(string.format("%s\t%d\t%s\n", os.date("%Y-%m-%dT%H:%M:%S"), job_id, saved))
    fh:close()
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `HISTORY_FILE` | `".slurm_history"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch run.sh; after job 99 is submitted | accepted; writes "	99	sbatch	/scratch/alice/r1	run.sh" to /home/alice/.slurm_history |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
