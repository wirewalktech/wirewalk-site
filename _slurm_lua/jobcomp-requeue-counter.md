---
layout: script
title: "Flag jobs that keep getting requeued"
seo_title: "Flag jobs that keep getting requeued - Slurm jobcomp.lua"
description: "Log a warning when a job finishes a run with a high restart count. A job on its tenth requeue is usually crashing a node each time or being preempted in a..."
summary: "Log a warning when a job finishes a run with a high restart count. A job on its tenth requeue is usually crashing a node each time or being preempted in a loop."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-requeue-counter.lua"
download: /assets/slurm-lua/jobcomp-requeue-counter.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua flag jobs that keep getting requeued", "slurm job completion records", "jobcomp requeue counter"]
related:
  - { slug: jobcomp-prometheus-textfile, title: "Export job completion counters for Prometheus" }
  - { slug: jobcomp-user-failure-streak, title: "Warn about users with a streak of failed jobs" }
  - { slug: jobcomp-large-job-log, title: "Log the completion of large jobs" }
  - { slug: jobcomp-start-events, title: "Log job start events" }
  - { slug: single-node-partition-guard, title: "Keep multi-node jobs out of serial partitions" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-requeue-counter.lua](/assets/slurm-lua/jobcomp-requeue-counter.lua){: .download-link} 30 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-requeue-counter.lua
  Flag jobs that keep getting requeued

  Log a warning when a job finishes a run with a high restart count. A job
  on its tenth requeue is usually crashing a node each time or being
  preempted in a loop.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-requeue-counter/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_RESTARTS = 5

function slurm_jobcomp_log_record(job_rec, event)
  if event == "job finish" and (job_rec.restart_cnt or 0) >= MAX_RESTARTS then
    slurm.log_info("jobcomp: job %d (user %s) has restarted %d times; last nodes %s", job_rec.job_id,
                   tostring(job_rec.user_name), job_rec.restart_cnt, tostring(job_rec.nodes))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_RESTARTS` | `5` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED, restart_cnt = 7 | message contains "job 4242 (user alice) has restarted 7 times" |
| event "job finish", job in state COMPLETED | completes without error |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
