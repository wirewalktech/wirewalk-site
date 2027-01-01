---
layout: script
title: "Write a one-line text record per finished job"
seo_title: "Write a one-line text record per finished job (jobcomp.lua)"
description: "Append a readable one-line record for each finished job to a local file: id, user, account, partition, state, elapsed time, CPUs and node list."
summary: "Append a readable one-line record for each finished job to a local file: id, user, account, partition, state, elapsed time, CPUs and node list. A scriptable replacement for jobcomp/filetxt."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-text-log.lua"
download: /assets/slurm-lua/jobcomp-text-log.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua write a one-line text record per finished job", "slurm job completion records", "jobcomp text log"]
related:
  - { slug: jobcomp-jsonl, title: "Write finished jobs as JSON lines" }
  - { slug: jobcomp-csv, title: "Write finished jobs to a CSV file" }
  - { slug: jobcomp-failed-jobs-log, title: "Log only jobs that did not complete cleanly" }
  - { slug: jobcomp-oom-log, title: "Keep a list of out-of-memory jobs" }
  - { slug: require-shebang, title: "Require a shebang line in batch scripts" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-text-log.lua](/assets/slurm-lua/jobcomp-text-log.lua){: .download-link} 56 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-text-log.lua
  Write a one-line text record per finished job

  Append a readable one-line record for each finished job to a local file:
  id, user, account, partition, state, elapsed time, CPUs and node list. A
  scriptable replacement for jobcomp/filetxt.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-text-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/jobcomp.log"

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
  if event ~= "job finish" then return slurm.SUCCESS end
  append_line(LOG_FILE, string.format("%s JobId=%d User=%s Account=%s Partition=%s State=%s Elapsed=%d CPUs=%d Nodes=%s Name=%s",
                                      os.date("%Y-%m-%dT%H:%M:%S", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                      tostring(job_rec.account), tostring(job_rec.partition), state_name(job_rec.job_state),
                                      elapsed_of(job_rec), job_rec.total_cpus or 0, tostring(job_rec.nodes), tostring(job_rec.name)))
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/jobcomp.log"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED | writes "JobId=4242 User=alice Account=physics Partition=batch State=COMPLETED…" to /var/log/slurm/jobcomp.log |
| event "job start", job in state COMPLETED | writes nothing to /var/log/slurm/jobcomp.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
