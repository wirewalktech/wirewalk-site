---
layout: script
title: "Suggest --gpus instead of --gres=gpu"
seo_title: "Suggest --gpus instead of --gres=gpu - Slurm cli_filter.lua"
description: "Tell users who write --gres=gpu:N about the newer --gpus family of options, which also enable --cpus-per-gpu and --mem-per-gpu."
summary: "Tell users who write --gres=gpu:N about the newer --gpus family of options, which also enable --cpus-per-gpu and --mem-per-gpu."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-guidance
category_title: "cli_filter: hints and logging"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-suggest-gpus-option.lua"
download: /assets/slurm-lua/cli-suggest-gpus-option.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua suggest --gpus instead of --gres=gpu", "slurm cli_filter: hints and logging", "cli suggest gpus option"]
related:
  - { slug: cli-warn-large-request, title: "Ask users to double-check very large requests" }
  - { slug: cli-warn-no-output-dir, title: "Remind users that output directories are not created" }
  - { slug: cli-syslog-submissions, title: "Send a syslog line for every client submission" }
  - { slug: cli-log-submission, title: "Print the job id and a status command after submit" }
  - { slug: clamp-time-limit, title: "Lower oversized time limits instead of rejecting" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-suggest-gpus-option.lua](/assets/slurm-lua/cli-suggest-gpus-option.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-suggest-gpus-option.lua
  Suggest --gpus instead of --gres=gpu

  Tell users who write --gres=gpu:N about the newer --gpus family of
  options, which also enable --cpus-per-gpu and --mem-per-gpu.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-suggest-gpus-option/
  Wirewalk Advisory. Provided as is, without warranty.
]]


local function client_note(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local gres = options["gres"]
  if gres ~= nil and gres:match("^gpu") and options["gpus"] == nil then
    client_note("Tip: --gpus-per-node=%s does the same as --gres=%s and works with --cpus-per-gpu and --mem-per-gpu.",
                gres:gsub("^gpu:?", ""), gres)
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

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| sbatch --gres=gpu:a100:2 | accepted; message contains "--gpus-per-node=a100:2" |
| sbatch --gres=tmp:10 | accepted |
| sbatch | accepted |

{% endraw %}
