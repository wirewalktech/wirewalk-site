---
layout: script
title: "Catch tiny --mem values missing a unit"
seo_title: "Catch tiny --mem values missing a unit - Slurm cli_filter.lua"
description: "Reject --mem and --mem-per-cpu values that are small bare numbers, such as --mem=16. Slurm reads them as megabytes; the user nearly always meant gigabytes."
summary: "Reject --mem and --mem-per-cpu values that are small bare numbers, such as --mem=16. Slurm reads them as megabytes; the user nearly always meant gigabytes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-reject-mem-without-unit.lua"
download: /assets/slurm-lua/cli-reject-mem-without-unit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua catch tiny --mem values missing a unit", "slurm cli_filter: client-side validation", "cli reject mem without unit"]
related:
  - { slug: cli-require-time, title: "Require --time in the Slurm client" }
  - { slug: cli-require-account, title: "Require --account in the Slurm client" }
  - { slug: cli-block-wrap, title: "Block sbatch --wrap in the client" }
  - { slug: cli-require-partition-for-gpus, title: "Require a partition when requesting GPUs" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-reject-mem-without-unit.lua](/assets/slurm-lua/cli-reject-mem-without-unit.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-reject-mem-without-unit.lua
  Catch tiny --mem values missing a unit

  Reject --mem and --mem-per-cpu values that are small bare numbers, such as
  --mem=16. Slurm reads them as megabytes; the user nearly always meant
  gigabytes.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-reject-mem-without-unit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SMALLEST_MB = 256 -- bare numbers below this are treated as a missing unit

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  for _, key in ipairs({ "mem", "mem-per-cpu", "mem-per-gpu" }) do
    local value = options[key]
    if value ~= nil and value:match("^%d+$") and tonumber(value) > 0 and tonumber(value) < SMALLEST_MB then
      return client_reject("--%s=%s means %s MB. If you meant gigabytes, write --%s=%sG.", key, value, value, key, value)
    end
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
| `SMALLEST_MB` | `256` | bare numbers below this are treated as a missing unit |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch --mem=16 | rejected (slurm.ERROR); message contains "--mem=16G" |
| sbatch --mem=16G | accepted |
| sbatch --mem=4000 | accepted |
| sbatch --mem=0 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
