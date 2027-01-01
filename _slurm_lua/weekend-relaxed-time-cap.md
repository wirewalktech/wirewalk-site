---
layout: script
title: "Allow longer jobs at weekends"
seo_title: "Allow longer jobs at weekends - Slurm job_submit.lua"
description: "Apply a normal time cap on weekdays and a longer one for jobs submitted from Friday evening to Sunday, when the machine is quieter and long runs disturb..."
summary: "Apply a normal time cap on weekdays and a longer one for jobs submitted from Friday evening to Sunday, when the machine is quieter and long runs disturb fewer people."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "weekend-relaxed-time-cap.lua"
download: /assets/slurm-lua/weekend-relaxed-time-cap.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua allow longer jobs at weekends", "slurm maintenance windows and time-of-day rules", "weekend relaxed time cap"]
related:
  - { slug: block-submissions-flag-file, title: "Close the queue with a flag file" }
  - { slug: hold-submissions-flag-file, title: "Accept but hold jobs while a flag file exists" }
  - { slug: defer-partition-to-night, title: "Defer jobs in a night partition until evening" }
  - { slug: defer-large-jobs-to-night, title: "Start large jobs only outside working hours" }
  - { slug: restrict-dependency-types, title: "Allow only selected dependency types" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download weekend-relaxed-time-cap.lua](/assets/slurm-lua/weekend-relaxed-time-cap.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
--[[
  weekend-relaxed-time-cap.lua
  Allow longer jobs at weekends

  Apply a normal time cap on weekdays and a longer one for jobs submitted
  from Friday evening to Sunday, when the machine is quieter and long runs
  disturb fewer people.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/weekend-relaxed-time-cap/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WEEKDAY_CAP = 1440 -- minutes
local WEEKEND_CAP = 3600
local FRIDAY_FROM_HOUR = 18

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local weekend = clock.wday == 7 or clock.wday == 1 or (clock.wday == 6 and clock.hour >= FRIDAY_FROM_HOUR)
  local cap = weekend and WEEKEND_CAP or WEEKDAY_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Time limit is capped at %s %s.", fmt_time(cap), weekend and "this weekend" or "on weekdays (longer at weekends)")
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
| `WEEKDAY_CAP` | `1440` | minutes |
| `WEEKEND_CAP` | `3600` |  |
| `FRIDAY_FROM_HOUR` | `18` |  |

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
| time_limit = 3000 | rejected (slurm.ERROR) |
| time_limit = 3000; at Fri 2027-01-01 19:00 UTC | accepted |
| time_limit = 3000; at Sat 2027-01-02 16:00 UTC | accepted |
| time_limit = 4000; at Sat 2027-01-02 16:00 UTC | rejected (slurm.ERROR) |
| time_limit = 600 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
