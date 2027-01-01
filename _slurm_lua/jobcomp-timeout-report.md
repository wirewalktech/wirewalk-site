---
layout: script
title: "Log jobs killed at their time limit"
seo_title: "Log jobs killed at their time limit - Slurm jobcomp.lua"
description: "Record each job that hit its time limit, with the limit it had. Users who time out repeatedly at the same limit need a checkpointing conversation, not..."
summary: "Record each job that hit its time limit, with the limit it had. Users who time out repeatedly at the same limit need a checkpointing conversation, not more walltime."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-timeout-report.lua"
download: /assets/slurm-lua/jobcomp-timeout-report.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua log jobs killed at their time limit", "slurm job completion records", "jobcomp timeout report"]
related:
  - { slug: jobcomp-short-job-detector, title: "Detect floods of very short jobs" }
  - { slug: jobcomp-node-fail-tracker, title: "Track which nodes failed under jobs" }
  - { slug: jobcomp-gpu-hours-ledger, title: "Keep a GPU-hours ledger by account" }
  - { slug: jobcomp-core-hours-daily, title: "Write core-hours per account to daily files" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-timeout-report.lua](/assets/slurm-lua/jobcomp-timeout-report.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-timeout-report.lua
  Log jobs killed at their time limit

  Record each job that hit its time limit, with the limit it had. Users who
  time out repeatedly at the same limit need a checkpointing conversation,
  not more walltime.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-timeout-report/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/timeouts.log"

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
  if event == "job finish" and state_name(job_rec.job_state) == "TIMEOUT" then
    append_line(LOG_FILE, string.format("%s job=%d user=%s limit_min=%d name=%s",
                                        os.date("%Y-%m-%d", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                        job_rec.time_limit or 0, tostring(job_rec.name)))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/timeouts.log"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state TIMEOUT | writes "job=4242 user=alice limit_min=120 name=relax" to /var/log/slurm/timeouts.log |
| event "job finish", job in state COMPLETED | writes nothing to /var/log/slurm/timeouts.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
