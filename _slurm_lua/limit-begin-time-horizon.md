---
layout: script
title: "Limit how far ahead --begin can defer a job"
seo_title: "Limit how far ahead --begin can defer a job (job_submit.lua)"
description: "Reject jobs whose --begin time is further in the future than a set number of days. Jobs parked for months clutter the queue and usually outlive the..."
summary: "Reject jobs whose --begin time is further in the future than a set number of days. Jobs parked for months clutter the queue and usually outlive the account they were submitted under."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "limit-begin-time-horizon.lua"
download: /assets/slurm-lua/limit-begin-time-horizon.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit how far ahead --begin can defer a job", "slurm walltime and time limits", "limit begin time horizon"]
related:
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
  - { slug: default-time-limit-by-qos, title: "Set a default time limit from the QOS" }
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
  - { slug: cap-gpu-hours, title: "Cap GPU-hours per Slurm job" }
  - { slug: defer-partition-to-night, title: "Defer jobs in a night partition until evening" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download limit-begin-time-horizon.lua](/assets/slurm-lua/limit-begin-time-horizon.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  limit-begin-time-horizon.lua
  Limit how far ahead --begin can defer a job

  Reject jobs whose --begin time is further in the future than a set number
  of days. Jobs parked for months clutter the queue and usually outlive the
  account they were submitted under.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/limit-begin-time-horizon/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_DAYS = 30 -- furthest allowed start deferral

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local b = job_desc.begin_time
  if b ~= nil and b > 0 and b - os.time() > MAX_DAYS * 86400 then
    return reject("--begin may be at most %d days from now.", MAX_DAYS)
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
| `MAX_DAYS` | `30` | furthest allowed start deferral |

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
| begin_time = 1801497600 | rejected (slurm.ERROR) |
| begin_time = 1798905600 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
