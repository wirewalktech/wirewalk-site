---
layout: script
title: "Dump client options as JSON on demand"
seo_title: "Dump client options as JSON on demand - Slurm cli_filter.lua"
description: "When a debug environment variable is set, print every option the client is about to send, as JSON."
summary: "When a debug environment variable is set, print every option the client is about to send, as JSON. Lets support staff see the fully merged result of defaults, script and command line."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-debug-dump-options.lua"
download: /assets/slurm-lua/cli-debug-dump-options.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua dump client options as json on demand", "slurm cli_filter: hints and logging", "cli debug dump options"]
related:
  - { slug: cli-warn-gpu-without-cpus, title: "Warn about GPU jobs with a single CPU" }
  - { slug: cli-write-job-id-file, title: "Write the new job id to a file" }
  - { slug: cli-suggest-gpus-option, title: "Suggest --gpus instead of --gres=gpu" }
  - { slug: cli-warn-large-request, title: "Ask users to double-check very large requests" }
  - { slug: reject-mixed-gpu-options, title: "Reject jobs mixing several GPU options" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-debug-dump-options.lua](/assets/slurm-lua/cli-debug-dump-options.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-debug-dump-options.lua
  Dump client options as JSON on demand

  When a debug environment variable is set, print every option the client is
  about to send, as JSON. Lets support staff see the fully merged result of
  defaults, script and command line.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-debug-dump-options/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEBUG_VAR = "SLURM_CLI_DEBUG"

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  if os.getenv(DEBUG_VAR) == "1" then
    slurm.log_info("%s options: %s", options["type"], slurm.json_cli_options(options))
    slurm.log_info("environment: %s", slurm.json_env())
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
| `DEBUG_VAR` | `"SLURM_CLI_DEBUG"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch | accepted; message contains "sbatch options:" |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
