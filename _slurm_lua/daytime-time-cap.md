---
layout: script
title: "Apply a shorter time cap during working hours"
seo_title: "Apply a shorter time cap during working hours (job_submit.lua)"
description: "Cap time limits more tightly for jobs submitted during weekday working hours in selected partitions, so daytime turnaround stays quick."
summary: "Cap time limits more tightly for jobs submitted during weekday working hours in selected partitions, so daytime turnaround stays quick. Evening and weekend submissions are not affected."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "daytime-time-cap.lua"
download: /assets/slurm-lua/daytime-time-cap.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua apply a shorter time cap during working hours", "slurm maintenance windows and time-of-day rules", "daytime time cap"]
related:
  - { slug: clamp-time-to-shutdown, title: "Shorten jobs to finish before a planned shutdown" }
  - { slug: show-notice-from-file, title: "Show a site notice on every submission" }
  - { slug: close-partition-on-date, title: "Stop accepting jobs in a partition after a date" }
  - { slug: restrict-account-to-hours, title: "Limit an account to set hours of the day" }
  - { slug: cap-time-by-partition-table, title: "Apply per-partition time caps from a table" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download daytime-time-cap.lua](/assets/slurm-lua/daytime-time-cap.lua){: .download-link} 59 lines, Lua 5.1 to 5.4.

```lua
--[[
  daytime-time-cap.lua
  Apply a shorter time cap during working hours

  Cap time limits more tightly for jobs submitted during weekday working
  hours in selected partitions, so daytime turnaround stays quick. Evening
  and weekend submissions are not affected.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/daytime-time-cap/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PARTITION = "debug"
local DAY_START = 8
local DAY_END = 18
local DAY_CAP_MINUTES = 15

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- True when the request names the given partition (alone or in a list).
local function in_partition(job_desc, wanted)
  if job_desc.partition == nil then return false end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    if name == wanted then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or not in_partition(job_desc, PARTITION) then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local working = clock.wday >= 2 and clock.wday <= 6 and clock.hour >= DAY_START and clock.hour < DAY_END
  if working and (t == slurm.INFINITE or t > DAY_CAP_MINUTES) then
    return reject("Between %d:00 and %d:00 on weekdays, jobs in %s are limited to %d minutes.", DAY_START, DAY_END, PARTITION, DAY_CAP_MINUTES)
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
| `PARTITION` | `"debug"` |  |
| `DAY_START` | `8` |  |
| `DAY_END` | `18` |  |
| `DAY_CAP_MINUTES` | `15` |  |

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
| partition = "debug"; time_limit = 30 | rejected (slurm.ERROR) |
| partition = "debug"; time_limit = 10 | accepted |
| partition = "debug"; time_limit = 30; at Sat 2027-01-02 16:00 UTC | accepted |
| partition = "batch"; time_limit = 300 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
