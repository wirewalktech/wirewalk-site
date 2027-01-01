---
layout: script
title: "Accept but hold jobs while a flag file exists"
seo_title: "Accept but hold jobs while a flag file exists (job_submit.lua)"
description: "While a flag file exists, accept submissions but place them on hold. Workflows keep submitting, nothing starts, and an administrator releases the backlog..."
summary: "While a flag file exists, accept submissions but place them on hold. Workflows keep submitting, nothing starts, and an administrator releases the backlog afterwards."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "hold-submissions-flag-file.lua"
download: /assets/slurm-lua/hold-submissions-flag-file.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua accept but hold jobs while a flag file exists", "slurm maintenance windows and time-of-day rules", "hold submissions flag file"]
related:
  - { slug: defer-partition-to-night, title: "Defer jobs in a night partition until evening" }
  - { slug: defer-large-jobs-to-night, title: "Start large jobs only outside working hours" }
  - { slug: daytime-time-cap, title: "Apply a shorter time cap during working hours" }
  - { slug: clamp-time-to-shutdown, title: "Shorten jobs to finish before a planned shutdown" }
  - { slug: hold-large-jobs-for-review, title: "Hold very large jobs for administrator review" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download hold-submissions-flag-file.lua](/assets/slurm-lua/hold-submissions-flag-file.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  hold-submissions-flag-file.lua
  Accept but hold jobs while a flag file exists

  While a flag file exists, accept submissions but place them on hold.
  Workflows keep submitting, nothing starts, and an administrator releases
  the backlog afterwards.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/hold-submissions-flag-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FLAG_FILE = "/etc/slurm/hold_new_jobs"

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Submit the job held (priority 0) so an administrator has to release it.
local function hold(job_desc)
  job_desc.priority = 0
end

local function check(job_desc, part_list, uid, job_rec)
  local fh = io.open(FLAG_FILE, "r")
  if fh == nil or uid == 0 then
    if fh then fh:close() end
    return slurm.SUCCESS
  end
  fh:close()
  hold(job_desc)
  note("The cluster is in maintenance. Your job was accepted and is on hold; it will be released when maintenance ends.")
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
| `FLAG_FILE` | `"/etc/slurm/hold_new_jobs"` |  |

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
| a request with nothing set; /etc/slurm/hold_new_jobs contains nothing | accepted; priority = 0 |
| a request with nothing set | accepted; priority left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Jobs held this way carry an administrator hold. Release them with: scontrol release <jobids>.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
