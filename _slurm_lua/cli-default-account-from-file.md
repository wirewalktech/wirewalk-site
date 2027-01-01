---
layout: script
title: "Read the default account from a per-user file"
seo_title: "Read the default account from a per-user file (cli_filter.lua)"
description: "Set the default account from a one-line file in the user's home directory, letting people switch their default project without asking an administrator to..."
summary: "Set the default account from a one-line file in the user's home directory, letting people switch their default project without asking an administrator to change the association."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cli-defaults
category_title: "cli_filter: client-side defaults"
kind_label: "Slurm cli_filter/lua script"
code_language: lua
filename: "cli-default-account-from-file.lua"
download: /assets/slurm-lua/cli-default-account-from-file.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm cli_filter lua read the default account from a per-user file", "slurm cli_filter: client-side defaults", "cli default account from file"]
related:
  - { slug: cli-default-output-pattern, title: "Default sbatch output file name pattern" }
  - { slug: cli-default-gres-flags, title: "Default --gres-flags=enforce-binding in the client" }
  - { slug: cli-default-cpu-bind, title: "Default srun CPU binding to cores" }
  - { slug: cli-default-mpi-type, title: "Default srun --mpi plugin" }
  - { slug: block-root-account, title: "Block user jobs charged to the root account" }
---
{% raw %}
## Where it runs

This is a `cli_filter/lua` script. It runs inside the user's own `sbatch`, `salloc` or `srun` process on the submit host: `slurm_cli_setup_defaults()` before options are parsed, `slurm_cli_pre_submit()` just before the request is sent and `slurm_cli_post_submit()` after the job id comes back. Messages appear straight in the user's terminal and the controller does no extra work.

## The script

[Download cli-default-account-from-file.lua](/assets/slurm-lua/cli-default-account-from-file.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  cli-default-account-from-file.lua
  Read the default account from a per-user file

  Set the default account from a one-line file in the user's home directory,
  letting people switch their default project without asking an
  administrator to change the association.

  Slurm cli_filter/lua plugin script (runs inside sbatch, salloc and srun).
  Install as cli_filter.lua beside slurm.conf with CliFilterPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cli-default-account-from-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FILE_NAME = ".slurm_default_account"

function slurm_cli_setup_defaults(options, early_pass)
  local home = os.getenv("HOME")
  if home == nil then return slurm.SUCCESS end
  local fh = io.open(home .. "/" .. FILE_NAME, "r")
  if fh == nil then return slurm.SUCCESS end
  local account = fh:read("*l")
  fh:close()
  if account ~= nil and account:match("^[%w_%-]+$") then options["account"] = account end
  return slurm.SUCCESS
end

function slurm_cli_pre_submit(options, pack_offset)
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
| `FILE_NAME` | `".slurm_default_account"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on every host where users run `sbatch`, `salloc` or `srun` (login nodes and compute nodes) and name it `cli_filter.lua`.
2. Set `CliFilterPlugins=lua` in `slurm.conf` and run `scontrol reconfigure`.
3. Run a command with `-v` to see the filter's log lines.

Only one `cli_filter.lua` is loaded. To combine several of these scripts, merge the bodies of their three functions into one file.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| sbatch; defaults pass; /home/alice/.slurm_default_account contains "physics" | accepted; account = "physics" |
| sbatch; defaults pass | accepted; account left unset |
| sbatch; defaults pass; /home/alice/.slurm_default_account contains "bad name; rm" | accepted; account left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
