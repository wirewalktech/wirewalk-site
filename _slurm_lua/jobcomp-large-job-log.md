---
layout: script
title: "Log the completion of large jobs"
seo_title: "Log the completion of large jobs - Slurm jobcomp.lua"
description: "Write a log line whenever a job above a node or GPU threshold finishes, with its state and run time."
summary: "Write a log line whenever a job above a node or GPU threshold finishes, with its state and run time. Operators see how the big runs ended without querying accounting."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-large-job-log.lua"
download: /assets/slurm-lua/jobcomp-large-job-log.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua log the completion of large jobs", "slurm job completion records", "jobcomp large job log"]
related:
  - { slug: jobcomp-start-events, title: "Log job start events" }
  - { slug: jobcomp-hold-release-audit, title: "Audit job hold and release events" }
  - { slug: jobcomp-text-log, title: "Write a one-line text record per finished job" }
  - { slug: jobcomp-jsonl, title: "Write finished jobs as JSON lines" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-large-job-log.lua](/assets/slurm-lua/jobcomp-large-job-log.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-large-job-log.lua
  Log the completion of large jobs

  Write a log line whenever a job above a node or GPU threshold finishes,
  with its state and run time. Operators see how the big runs ended without
  querying accounting.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-large-job-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BIG_NODES = 32
local BIG_GPUS = 8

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

-- GPUs in a formatted TRES string such as "cpu=8,mem=64G,node=1,gres/gpu=2".
local function gpus_allocated(tres)
  return tonumber((tres or ""):match("gres/gpu=(%d+)")) or 0
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local gpus = gpus_allocated(job_rec.tres_fmt_alloc_str)
  if (job_rec.total_nodes or 0) >= BIG_NODES or gpus >= BIG_GPUS then
    slurm.log_info("jobcomp: large job %d user=%s nodes=%d gpus=%d state=%s elapsed_min=%d", job_rec.job_id, tostring(job_rec.user_name),
                   job_rec.total_nodes or 0, gpus, state_name(job_rec.job_state), math.floor(elapsed_of(job_rec) / 60))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BIG_NODES` | `32` |  |
| `BIG_GPUS` | `8` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED, total_nodes = 64 | message contains "large job 4242 user=alice nodes=64 gpus=0 state=COMPLETED elapsed_min…" |
| event "job finish", job in state COMPLETED | completes without error |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
