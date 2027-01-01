---
layout: script
title: "Check partition names in the client"
seo_title: "Check partition names in the client - Slurm cli_filter.lua"
description: "Compare -p against the list of partitions and suggest the closest match for a near miss, so a typo is corrected at the prompt."
summary: "Compare -p against the list of partitions and suggest the closest match for a near miss, so a typo is corrected at the prompt."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-validate-partition-names.lua"
download: /assets/slurm-lua/cli-validate-partition-names.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua check partition names in the client", "slurm cli_filter: client-side validation", "cli validate partition names"]
related:
  - { slug: cli-block-x11-for-batch, title: "Reject --x11 on sbatch" }
  - { slug: cli-block-root, title: "Refuse to submit jobs as root" }
  - { slug: cli-block-submit-from-home, title: "Refuse sbatch from the top of the home directory" }
  - { slug: cli-cap-interactive-tasks, title: "Cap task count for interactive commands" }
  - { slug: reject-unknown-partition, title: "Reject unknown or inaccessible partition names" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-validate-partition-names.lua](/assets/slurm-lua/cli-validate-partition-names.lua){: .download-link} 50 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-validate-partition-names.lua
  Check partition names in the client

  Compare -p against the list of partitions and suggest the closest match
  for a near miss, so a typo is corrected at the prompt.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-validate-partition-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PARTITIONS = { batch = true, debug = true, gpu = true, long = true, bigmem = true }

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wanted = options["partition"]
  if wanted == nil then return slurm.SUCCESS end
  for name in wanted:gmatch("[^,]+") do
    if not PARTITIONS[name] then
      local hint = ""
      for known in pairs(PARTITIONS) do
        if known:lower() == name:lower() or known:sub(1, 3) == name:sub(1, 3) then hint = " Did you mean '" .. known .. "'?" end
      end
      return client_reject("Unknown partition '%s'.%s", name, hint)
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
| `PARTITIONS` | `{ batch = true, debug = true, gpu = true, long = true, bigm…` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch --partition=GPU | rejected (slurm.ERROR); message contains "Did you mean 'gpu'?" |
| sbatch --partition=batch,gpu | accepted |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The partition list is a copy in the script and must be updated with slurm.conf.

{% endraw %}
