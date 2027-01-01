---
layout: script
title: "Start large jobs only outside working hours"
seo_title: "Start large jobs only outside working hours (job_submit.lua)"
description: "Defer jobs above a CPU threshold to the evening when they are submitted during the working day, keeping daytime capacity for short interactive and test work."
summary: "Defer jobs above a CPU threshold to the evening when they are submitted during the working day, keeping daytime capacity for short interactive and test work."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "defer-large-jobs-to-night.lua"
download: /assets/slurm-lua/defer-large-jobs-to-night.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua start large jobs only outside working hours", "slurm maintenance windows and time-of-day rules", "defer large jobs to night"]
related:
  - { slug: daytime-time-cap, title: "Apply a shorter time cap during working hours" }
  - { slug: clamp-time-to-shutdown, title: "Shorten jobs to finish before a planned shutdown" }
  - { slug: show-notice-from-file, title: "Show a site notice on every submission" }
  - { slug: close-partition-on-date, title: "Stop accepting jobs in a partition after a date" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download defer-large-jobs-to-night.lua](/assets/slurm-lua/defer-large-jobs-to-night.lua){: .download-link} 59 lines, Lua 5.1 to 5.4.

```lua
--[[
  defer-large-jobs-to-night.lua
  Start large jobs only outside working hours

  Defer jobs above a CPU threshold to the evening when they are submitted
  during the working day, keeping daytime capacity for short interactive and
  test work.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/defer-large-jobs-to-night/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LARGE_CPUS = 512
local DAY_START = 8
local DAY_END = 18

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

local function check(job_desc, part_list, uid, job_rec)
  if cpu_count(job_desc) < LARGE_CPUS then return slurm.SUCCESS end
  local clock = os.date("*t", os.time())
  local weekday = clock.wday >= 2 and clock.wday <= 6
  if weekday and clock.hour >= DAY_START and clock.hour < DAY_END and (job_desc.begin_time == nil or job_desc.begin_time == 0) then
    clock.hour, clock.min, clock.sec = DAY_END, 0, 0
    job_desc.begin_time = os.time(clock)
    note("Jobs of %d CPUs or more start after %d:00 on weekdays.", LARGE_CPUS, DAY_END)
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
| `LARGE_CPUS` | `512` |  |
| `DAY_START` | `8` |  |
| `DAY_END` | `18` |  |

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
| num_tasks = 1024 | accepted; begin_time = 1798826400 |
| num_tasks = 8 | accepted; begin_time left unset |
| num_tasks = 1024; at Sat 2027-01-02 16:00 UTC | accepted; begin_time left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
