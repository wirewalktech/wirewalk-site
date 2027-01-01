---
layout: script
title: "Allow only approved script interpreters"
seo_title: "Allow only approved script interpreters - Slurm job_submit.lua"
description: "Accept batch scripts only when their shebang names an approved interpreter. Stops scripts pointing at interpreters in home directories that do not exist..."
summary: "Accept batch scripts only when their shebang names an approved interpreter. Stops scripts pointing at interpreters in home directories that do not exist on compute nodes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-shebang-interpreters.lua"
download: /assets/slurm-lua/restrict-shebang-interpreters.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua allow only approved script interpreters", "slurm batch script checks", "restrict shebang interpreters"]
related:
  - { slug: warn-no-launcher-in-multinode-script, title: "Warn when a multi-node script never calls srun" }
  - { slug: block-placeholder-jobs, title: "Reject jobs that only sleep to hold resources" }
  - { slug: block-crypto-miners, title: "Reject batch scripts that launch crypto miners" }
  - { slug: block-sbatch-wrap, title: "Block sbatch --wrap submissions" }
  - { slug: restrict-mail-domains, title: "Allow job email only to approved domains" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-shebang-interpreters.lua](/assets/slurm-lua/restrict-shebang-interpreters.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-shebang-interpreters.lua
  Allow only approved script interpreters

  Accept batch scripts only when their shebang names an approved
  interpreter. Stops scripts pointing at interpreters in home directories
  that do not exist on compute nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-shebang-interpreters/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED = { bash = true, sh = true, zsh = true, python = true, perl = true, Rscript = true }
local ALLOWED_NAMES = "bash, sh, zsh, python, perl, Rscript"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local first = job_desc.script:match("^#!%s*([^\n]*)") or ""
  local prog, arg = first:match("^(%S+)%s*(%S*)")
  if prog == "/usr/bin/env" then prog = arg end
  local base = (prog or ""):match("([^/]+)$") or ""
  base = base:gsub("[%d%.]+$", "")
  if not ALLOWED[base] then
    return reject("Interpreter '%s' is not supported for batch scripts. Use one of: %s.", first, ALLOWED_NAMES)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ALLOWED` | `{ bash = true, sh = true, zsh = true, python = true, perl =…` |  |
| `ALLOWED_NAMES` | `"bash, sh, zsh, python, perl, Rscript"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| script = "#!/home/alice/bin/fish\n" | rejected (slurm.ERROR) |
| script = "#!/usr/bin/env python3.11\n" | accepted |
| script = "#!/bin/bash -l\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
