---
layout: script
title: "Defer jobs in a night partition until evening"
seo_title: "Defer jobs in a night partition until evening (job_submit.lua)"
description: "Set a start time of this evening on jobs submitted to the night partition during the day, so cheap off-peak work waits for the off-peak window without a..."
summary: "Set a start time of this evening on jobs submitted to the night partition during the day, so cheap off-peak work waits for the off-peak window without a separate reservation."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "defer-partition-to-night.lua"
download: /assets/slurm-lua/defer-partition-to-night.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua defer jobs in a night partition until evening", "slurm maintenance windows and time-of-day rules", "defer partition to night"]
related:
  - { slug: defer-large-jobs-to-night, title: "Start large jobs only outside working hours" }
  - { slug: daytime-time-cap, title: "Apply a shorter time cap during working hours" }
  - { slug: clamp-time-to-shutdown, title: "Shorten jobs to finish before a planned shutdown" }
  - { slug: show-notice-from-file, title: "Show a site notice on every submission" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download defer-partition-to-night.lua](/assets/slurm-lua/defer-partition-to-night.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
--[[
  defer-partition-to-night.lua
  Defer jobs in a night partition until evening

  Set a start time of this evening on jobs submitted to the night partition
  during the day, so cheap off-peak work waits for the off-peak window
  without a separate reservation.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/defer-partition-to-night/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NIGHT_PARTITION = "long"
local DAY_START = 7 -- hour of day, controller local time
local NIGHT_START = 20

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  if not in_partition(job_desc, NIGHT_PARTITION) then return slurm.SUCCESS end
  local now = os.time()
  local clock = os.date("*t", now)
  if clock.hour >= DAY_START and clock.hour < NIGHT_START and (job_desc.begin_time == nil or job_desc.begin_time == 0) then
    clock.hour, clock.min, clock.sec = NIGHT_START, 0, 0
    job_desc.begin_time = os.time(clock)
    note("Jobs in partition %s start after %d:00. Yours is scheduled for tonight.", NIGHT_PARTITION, NIGHT_START)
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
| `NIGHT_PARTITION` | `"long"` |  |
| `DAY_START` | `7` | hour of day, controller local time |
| `NIGHT_START` | `20` |  |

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
| partition = "long" | accepted; begin_time = 1798833600 |
| partition = "batch" | accepted; begin_time left unset |
| partition = "long"; at Fri 2027-01-01 22:00 UTC | accepted; begin_time left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Hours are in the controller's local time zone. The test cases assume UTC.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
