---
layout: script
title: "Log only jobs that did not complete cleanly"
seo_title: "Log only jobs that did not complete cleanly (jobcomp.lua)"
description: "Record failed, timed out, out-of-memory and node-failure jobs in their own file with the exit code and reason."
summary: "Record failed, timed out, out-of-memory and node-failure jobs in their own file with the exit code and reason. The list support staff actually read each morning."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-failed-jobs-log.lua"
download: /assets/slurm-lua/jobcomp-failed-jobs-log.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua log only jobs that did not complete cleanly", "slurm job completion records", "jobcomp failed jobs log"]
related:
  - { slug: jobcomp-oom-log, title: "Keep a list of out-of-memory jobs" }
  - { slug: jobcomp-timeout-report, title: "Log jobs killed at their time limit" }
  - { slug: jobcomp-short-job-detector, title: "Detect floods of very short jobs" }
  - { slug: jobcomp-node-fail-tracker, title: "Track which nodes failed under jobs" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-failed-jobs-log.lua](/assets/slurm-lua/jobcomp-failed-jobs-log.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-failed-jobs-log.lua
  Log only jobs that did not complete cleanly

  Record failed, timed out, out-of-memory and node-failure jobs in their own
  file with the exit code and reason. The list support staff actually read
  each morning.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-failed-jobs-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/failed_jobs.log"
local LOG_CANCELLED = false -- user cancellations are usually not interesting

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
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
  if event ~= "job finish" then return slurm.SUCCESS end
  local state = state_name(job_rec.job_state)
  if state == "COMPLETED" or (state == "CANCELLED" and not LOG_CANCELLED) then return slurm.SUCCESS end
  local code = job_rec.exit_code or 0
  append_line(LOG_FILE, string.format("%s job=%d user=%s state=%s exit=%d signal=%d reason=%s nodes=%s dir=%s",
                                      os.date("%Y-%m-%d %H:%M", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name), state,
                                      math.floor(code / 256), code % 128, tostring(job_rec.state_reason), tostring(job_rec.nodes), tostring(job_rec.work_dir)))
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/failed_jobs.log"` |  |
| `LOG_CANCELLED` | `false` | user cancellations are usually not interesting |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state FAILED, exit_code = 512 | writes "job=4242 user=alice state=FAILED exit=2 signal=0" to /var/log/slurm/failed_jobs.log |
| event "job finish", job in state COMPLETED | writes nothing to /var/log/slurm/failed_jobs.log |
| event "job finish", job in state CANCELLED | writes nothing to /var/log/slurm/failed_jobs.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
