---
layout: script
title: "Check --constraint feature names in the client"
seo_title: "Check --constraint feature names in the client"
description: "Validate feature names in --constraint against the site's list while the user is still at the prompt, listing the valid names on a typo."
summary: "Validate feature names in --constraint against the site's list while the user is still at the prompt, listing the valid names on a typo."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-validation
category_title: "cli_filter: client-side validation"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-validate-constraint-names.lua"
download: /assets/slurm-lua/cli-validate-constraint-names.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua check --constraint feature names in the client", "slurm cli_filter: client-side validation", "cli validate constraint names"]
related:
  - { slug: cli-block-exclusive-interactive, title: "Reject --exclusive on interactive commands" }
  - { slug: cli-require-mem, title: "Require a memory option in the client" }
  - { slug: cli-reject-mem-without-unit, title: "Catch tiny --mem values missing a unit" }
  - { slug: cli-require-time, title: "Require --time in the Slurm client" }
  - { slug: lowercase-constraints, title: "Lowercase feature names in --constraint" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-validate-constraint-names.lua](/assets/slurm-lua/cli-validate-constraint-names.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-validate-constraint-names.lua
  Check --constraint feature names in the client

  Validate feature names in --constraint against the site's list while the
  user is still at the prompt, listing the valid names on a typo.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-validate-constraint-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FEATURES = { icelake = true, skylake = true, a100 = true, ib = true }
local FEATURE_NAMES = "a100, ib, icelake, skylake"

-- cli_filter runs in the user's own process: log_error prints to their terminal.
local function client_reject(fmt, ...)
  slurm.log_error("%s", string.format(fmt, ...))
  return slurm.ERROR
end

function slurm_cli_setup_defaults(options, early_pass)
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
  local wanted = options["constraint"]
  if wanted == nil then return slurm.SUCCESS end
  for name in wanted:gmatch("[%a_][%w_%-%.]*") do
    if not FEATURES[name] then
      return client_reject("Unknown feature '%s' in --constraint. Valid: %s.", name, FEATURE_NAMES)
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
| `FEATURES` | `{ icelake = true, skylake = true, a100 = true, ib = true }` |  |
| `FEATURE_NAMES` | `"a100, ib, icelake, skylake"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch --constraint=icelake&ib | accepted |
| sbatch --constraint=icelak | rejected (slurm.ERROR) |
| sbatch | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
