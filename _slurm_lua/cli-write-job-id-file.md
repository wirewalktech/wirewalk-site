---
layout: script
title: "Write the new job id to a file"
seo_title: "Write the new job id to a file - Slurm cli_filter.lua"
description: "After submission, write the job id to the file named in an environment variable. Makes it easy for wrapper scripts and CI pipelines to pick up the id..."
summary: "After submission, write the job id to the file named in an environment variable. Makes it easy for wrapper scripts and CI pipelines to pick up the id without parsing sbatch output."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-write-job-id-file.lua"
download: /assets/slurm-lua/cli-write-job-id-file.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua write the new job id to a file", "slurm cli_filter: hints and logging", "cli write job id file"]
related:
  - { slug: cli-suggest-gpus-option, title: "Suggest --gpus instead of --gres=gpu" }
  - { slug: cli-warn-large-request, title: "Ask users to double-check very large requests" }
  - { slug: cli-warn-no-output-dir, title: "Remind users that output directories are not created" }
  - { slug: cli-syslog-submissions, title: "Send a syslog line for every client submission" }
  - { slug: jobcomp-csv, title: "Write finished jobs to a CSV file" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-write-job-id-file.lua](/assets/slurm-lua/cli-write-job-id-file.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-write-job-id-file.lua
  Write the new job id to a file

  After submission, write the job id to the file named in an environment
  variable. Makes it easy for wrapper scripts and CI pipelines to pick up
  the id without parsing sbatch output.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-write-job-id-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ENV_NAME = "SLURM_JOBID_FILE"

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  return slurm.SUCCESS
end

function slurm_cli_post_submit(offset, job_id, step_id)
  local path = os.getenv(ENV_NAME)
  if path == nil or path == "" then return slurm.SUCCESS end
  local fh = io.open(path, "w")
  if fh ~= nil then
    fh:write(string.format("%d\n", job_id))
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
| `ENV_NAME` | `"SLURM_JOBID_FILE"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch; after job 321 is submitted | accepted; writes "321" to /scratch/a/last_job |
| sbatch; after job 1234 is submitted | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
