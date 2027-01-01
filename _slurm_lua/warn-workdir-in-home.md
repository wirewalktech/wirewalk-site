---
layout: script
title: "Warn when a job runs from the home directory"
seo_title: "Warn when a job runs from the home directory (job_submit.lua)"
description: "Accept the job but tell the user that home directories are small and slow, and point them at scratch. A softer alternative to rejecting outright."
summary: "Accept the job but tell the user that home directories are small and slow, and point them at scratch. A softer alternative to rejecting outright."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-workdir-in-home.lua"
download: /assets/slurm-lua/warn-workdir-in-home.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when a job runs from the home directory", "slurm output paths and working directories", "warn workdir in home"]
related:
  - { slug: block-workdir-in-others-home, title: "Block jobs started from another user's home" }
  - { slug: reject-tilde-in-output-path, title: "Reject ~ in output paths" }
  - { slug: reject-shell-variables-in-output-path, title: "Reject shell variables in #SBATCH output paths" }
  - { slug: warn-unknown-filename-patterns, title: "Warn about unknown % patterns in output names" }
  - { slug: warn-home-mismatch, title: "Warn when HOME does not match the submitting user" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-workdir-in-home.lua](/assets/slurm-lua/warn-workdir-in-home.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-workdir-in-home.lua
  Warn when a job runs from the home directory

  Accept the job but tell the user that home directories are small and slow,
  and point them at scratch. A softer alternative to rejecting outright.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-workdir-in-home/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HOME_PREFIX = "/home/"
local SCRATCH_HINT = "/scratch/$USER"

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir
  if dir ~= nil and dir:sub(1, #HOME_PREFIX) == HOME_PREFIX then
    note("This job runs from your home directory. Home is limited in size and speed; use %s for job data.", SCRATCH_HINT)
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
| `HOME_PREFIX` | `"/home/"` |  |
| `SCRATCH_HINT` | `"/scratch/$USER"` |  |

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
| work_dir = "/home/alice/run" | accepted; message contains "home directory" |
| work_dir = "/scratch/alice" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
