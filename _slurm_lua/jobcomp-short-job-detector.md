---
layout: script
title: "Detect floods of very short jobs"
seo_title: "Detect floods of very short jobs - Slurm jobcomp.lua"
description: "Count jobs per user that ran for less than a minute and log a warning at each multiple of a threshold."
summary: "Count jobs per user that ran for less than a minute and log a warning at each multiple of a threshold. Thousands of few-second jobs cost more in scheduling than in compute."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-short-job-detector.lua"
download: /assets/slurm-lua/jobcomp-short-job-detector.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua detect floods of very short jobs", "slurm job completion records", "jobcomp short job detector"]
related:
  - { slug: jobcomp-node-fail-tracker, title: "Track which nodes failed under jobs" }
  - { slug: jobcomp-gpu-hours-ledger, title: "Keep a GPU-hours ledger by account" }
  - { slug: jobcomp-core-hours-daily, title: "Write core-hours per account to daily files" }
  - { slug: jobcomp-walltime-accuracy, title: "Log how much of the time limit each job used" }
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-short-job-detector.lua](/assets/slurm-lua/jobcomp-short-job-detector.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-short-job-detector.lua
  Detect floods of very short jobs

  Count jobs per user that ran for less than a minute and log a warning at
  each multiple of a threshold. Thousands of few-second jobs cost more in
  scheduling than in compute.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-short-job-detector/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHORT_SECONDS = 60
local WARN_EVERY = 500

-- Run time in seconds, 0 for jobs that never started.
local function elapsed_of(job_rec)
  local start, finish = job_rec.start_time or 0, job_rec.end_time or 0
  if start <= 0 or finish < start then return 0 end
  return finish - start
end

local short = {} -- user -> count

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" or (job_rec.start_time or 0) <= 0 then return slurm.SUCCESS end
  if elapsed_of(job_rec) >= SHORT_SECONDS then return slurm.SUCCESS end
  local user = tostring(job_rec.user_name)
  short[user] = (short[user] or 0) + 1
  if short[user] % WARN_EVERY == 0 then
    slurm.log_info("jobcomp: user %s has run %d jobs shorter than %d s since the script was loaded; suggest batching them", user, short[user], SHORT_SECONDS)
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SHORT_SECONDS` | `60` |  |
| `WARN_EVERY` | `500` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED, ran 10 s; repeated 500 times | message contains "user alice has run 500 jobs shorter than 60 s" |
| event "job finish", job in state COMPLETED; repeated 500 times | completes without error |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
