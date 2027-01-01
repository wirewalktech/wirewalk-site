---
layout: script
title: "Log how much of the time limit each job used"
seo_title: "Log how much of the time limit each job used (jobcomp.lua)"
description: "Log jobs that used only a small fraction of their requested walltime. Over-requested limits are the main thing that makes backfill scheduling worse than..."
summary: "Log jobs that used only a small fraction of their requested walltime. Over-requested limits are the main thing that makes backfill scheduling worse than it needs to be."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-walltime-accuracy.lua"
download: /assets/slurm-lua/jobcomp-walltime-accuracy.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua log how much of the time limit each job used", "slurm job completion records", "jobcomp walltime accuracy"]
related:
  - { slug: jobcomp-tag-admin-comment, title: "Add wait and run time to the admin comment" }
  - { slug: jobcomp-queue-wait-log, title: "Log queue wait time per job" }
  - { slug: jobcomp-spool-failure-notices, title: "Spool failed-job notices for an external mailer" }
  - { slug: jobcomp-requeue-counter, title: "Flag jobs that keep getting requeued" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-walltime-accuracy.lua](/assets/slurm-lua/jobcomp-walltime-accuracy.lua){: .download-link} 61 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-walltime-accuracy.lua
  Log how much of the time limit each job used

  Log jobs that used only a small fraction of their requested walltime.
  Over-requested limits are the main thing that makes backfill scheduling
  worse than it needs to be.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-walltime-accuracy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/overrequested_time.log"
local LOW_FRACTION = 0.1 -- log jobs that used less than this share of the limit
local MIN_LIMIT_MINUTES = 120 -- ignore short requests

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
end

-- Run time in seconds, 0 for jobs that never started.
local function elapsed_of(job_rec)
  local start, finish = job_rec.start_time or 0, job_rec.end_time or 0
  if start <= 0 or finish < start then return 0 end
  return finish - start
end

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" or state_name(job_rec.job_state) ~= "COMPLETED" then return slurm.SUCCESS end
  local limit = job_rec.time_limit or 0
  if limit <= 0 or limit >= slurm.NO_VAL or limit < MIN_LIMIT_MINUTES then return slurm.SUCCESS end
  local used = elapsed_of(job_rec) / (limit * 60)
  if used < LOW_FRACTION then
    append_line(LOG_FILE, string.format("%s user=%s job=%d requested_min=%d used_pct=%d", os.date("%Y-%m-%d", job_rec.end_time),
                                        tostring(job_rec.user_name), job_rec.job_id, limit, math.floor(used * 100)))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/overrequested_time.log"` |  |
| `LOW_FRACTION` | `0.1` | log jobs that used less than this share of the limit |
| `MIN_LIMIT_MINUTES` | `120` | ignore short requests |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED, time_limit = 2880 | writes "user=alice job=4242 requested_min=2880 used_pct=2" to /var/log/slurm/overrequested_time.log |
| event "job finish", job in state COMPLETED | writes nothing to /var/log/slurm/overrequested_time.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
