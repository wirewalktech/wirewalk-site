---
layout: script
title: "Send a syslog line for every client submission"
seo_title: "Send a syslog line for every client submission"
description: "Log each successful submission to the login node's syslog with user, job id and command type."
summary: "Log each successful submission to the login node's syslog with user, job id and command type. Gives security teams a record on the login node that users cannot edit."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-syslog-submissions.lua"
download: /assets/slurm-lua/cli-syslog-submissions.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua send a syslog line for every client submission", "slurm cli_filter: hints and logging", "cli syslog submissions"]
related:
  - { slug: cli-log-submission, title: "Print the job id and a status command after submit" }
  - { slug: cli-warn-pty-long-time, title: "Warn about long interactive pty sessions" }
  - { slug: cli-warn-time-as-minutes, title: "Explain bare-number --time values" }
  - { slug: cli-record-submission-history, title: "Keep a per-user history of submissions" }
  - { slug: log-every-submission, title: "Log one line per job submission" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-syslog-submissions.lua](/assets/slurm-lua/cli-syslog-submissions.lua){: .download-link} 35 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-syslog-submissions.lua
  Send a syslog line for every client submission

  Log each successful submission to the login node's syslog with user, job
  id and command type. Gives security teams a record on the login node that
  users cannot edit.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-syslog-submissions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  slurm.cli_store(0, options["type"])
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local kind = slurm.cli_retrieve(0) or "?"
  os.execute(string.format("logger -t slurm-cli -p user.info 'user=%s type=%s job=%d'",
                           (os.getenv("USER") or "?"):gsub("[^%w_%.%-]", ""), kind, job_id))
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
| sbatch; after job 77 is submitted | accepted; runs `logger -t slurm-cli -p user.info 'user=alice type=sbatch job=77'` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Spawns logger once per submission from the user's process. Harmless on login nodes, noticeable in tight submit loops.

{% endraw %}
