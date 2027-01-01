---
layout: script
title: "Keep a list of out-of-memory jobs"
seo_title: "Keep a list of out-of-memory jobs - Slurm jobcomp.lua"
description: "Append every job that ended in OUT_OF_MEMORY to a file with its memory allocation, so repeat offenders and under-sized defaults stand out."
summary: "Append every job that ended in OUT_OF_MEMORY to a file with its memory allocation, so repeat offenders and under-sized defaults stand out."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-oom-log.lua"
download: /assets/slurm-lua/jobcomp-oom-log.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua keep a list of out-of-memory jobs", "slurm job completion records", "jobcomp oom log"]
related:
  - { slug: jobcomp-timeout-report, title: "Log jobs killed at their time limit" }
  - { slug: jobcomp-short-job-detector, title: "Detect floods of very short jobs" }
  - { slug: jobcomp-node-fail-tracker, title: "Track which nodes failed under jobs" }
  - { slug: jobcomp-gpu-hours-ledger, title: "Keep a GPU-hours ledger by account" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-oom-log.lua](/assets/slurm-lua/jobcomp-oom-log.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-oom-log.lua
  Keep a list of out-of-memory jobs

  Append every job that ended in OUT_OF_MEMORY to a file with its memory
  allocation, so repeat offenders and under-sized defaults stand out.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-oom-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/oom_jobs.log"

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
  if event == "job finish" and state_name(job_rec.job_state) == "OUT_OF_MEMORY" then
    append_line(LOG_FILE, string.format("%s job=%d user=%s account=%s mem=%s partition=%s",
                                        os.date("%Y-%m-%d %H:%M", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                        tostring(job_rec.account), (job_rec.tres_fmt_alloc_str or ""):match("mem=([^,]+)") or "?", tostring(job_rec.partition)))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/oom_jobs.log"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state OUT_OF_MEMORY | writes "job=4242 user=alice account=physics mem=128G partition=batch" to /var/log/slurm/oom_jobs.log |
| event "job finish", job in state COMPLETED | writes nothing to /var/log/slurm/oom_jobs.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
