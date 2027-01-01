---
layout: script
title: "Shorten jobs to finish before a planned shutdown"
seo_title: "Shorten jobs to finish before a planned shutdown"
description: "Reduce time limits so jobs end before a planned shutdown time set in the script, and tell the user."
summary: "Reduce time limits so jobs end before a planned shutdown time set in the script, and tell the user. Jobs that cannot get a useful amount of time are rejected instead."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "clamp-time-to-shutdown.lua"
download: /assets/slurm-lua/clamp-time-to-shutdown.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua shorten jobs to finish before a planned shutdown", "slurm maintenance windows and time-of-day rules", "clamp time to shutdown"]
related:
  - { slug: show-notice-from-file, title: "Show a site notice on every submission" }
  - { slug: close-partition-on-date, title: "Stop accepting jobs in a partition after a date" }
  - { slug: restrict-account-to-hours, title: "Limit an account to set hours of the day" }
  - { slug: warn-allocation-period-end, title: "Remind users before the allocation period ends" }
  - { slug: require-training-for-partition, title: "Require training before using a partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download clamp-time-to-shutdown.lua](/assets/slurm-lua/clamp-time-to-shutdown.lua){: .download-link} 57 lines, Lua 5.1 to 5.4.

```lua
--[[
  clamp-time-to-shutdown.lua
  Shorten jobs to finish before a planned shutdown

  Reduce time limits so jobs end before a planned shutdown time set in the
  script, and tell the user. Jobs that cannot get a useful amount of time
  are rejected instead.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/clamp-time-to-shutdown/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHUTDOWN = { year = 2027, month = 1, day = 2, hour = 6, min = 0 } -- controller local time
local MIN_USEFUL_MINUTES = 30

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local remaining = math.floor((os.time(SHUTDOWN) - os.time()) / 60)
  local t = job_desc.time_limit
  if remaining <= 0 or remaining > 60 * 24 * 60 then return slurm.SUCCESS end
  if remaining < MIN_USEFUL_MINUTES then
    return reject("The cluster shuts down at %s. Please submit after it returns.", os.date("%Y-%m-%d %H:%M", os.time(SHUTDOWN)))
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > remaining then
    job_desc.time_limit = remaining
    note("The cluster shuts down at %s; time limit set to %d minutes so the job can run before then.",
         os.date("%Y-%m-%d %H:%M", os.time(SHUTDOWN)), remaining)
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
| `SHUTDOWN` | `{ year = 2027, month = 1, day = 2, hour = 6, min = 0 }` | controller local time |
| `MIN_USEFUL_MINUTES` | `30` |  |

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
| time_limit = 5000 | accepted; time_limit = 840 |
| time_limit = 60 | accepted; time_limit = 60 |
| a request with nothing set | accepted; time_limit = 840 |
| time_limit = 60; at Sat 2027-01-02 05:45 UTC | rejected (slurm.ERROR) |
| time_limit = 5000; at Mon 2027-01-04 16:00 UTC | accepted; time_limit = 5000 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Remember to remove or update the script after the shutdown. A maintenance reservation does this without a plugin and is usually the better tool.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
