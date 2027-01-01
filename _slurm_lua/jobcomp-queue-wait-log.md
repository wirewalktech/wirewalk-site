---
layout: script
title: "Log queue wait time per job"
seo_title: "Log queue wait time per job - Slurm jobcomp.lua"
description: "Append queue wait time for every started job, with partition and QOS. The raw material for answering whether waits really got worse this month."
summary: "Append queue wait time for every started job, with partition and QOS. The raw material for answering whether waits really got worse this month."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-queue-wait-log.lua"
download: /assets/slurm-lua/jobcomp-queue-wait-log.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua log queue wait time per job", "slurm job completion records", "jobcomp queue wait log"]
related:
  - { slug: jobcomp-spool-failure-notices, title: "Spool failed-job notices for an external mailer" }
  - { slug: jobcomp-requeue-counter, title: "Flag jobs that keep getting requeued" }
  - { slug: jobcomp-prometheus-textfile, title: "Export job completion counters for Prometheus" }
  - { slug: jobcomp-user-failure-streak, title: "Warn about users with a streak of failed jobs" }
  - { slug: cap-switch-wait, title: "Cap --switches count and wait time" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-queue-wait-log.lua](/assets/slurm-lua/jobcomp-queue-wait-log.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-queue-wait-log.lua
  Log queue wait time per job

  Append queue wait time for every started job, with partition and QOS. The
  raw material for answering whether waits really got worse this month.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-queue-wait-log/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/queue_wait.csv" -- start_epoch,partition,qos,account,cpus,wait_seconds

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" or (job_rec.start_time or 0) <= 0 then return slurm.SUCCESS end
  append_line(LOG_FILE, string.format("%d,%s,%s,%s,%d,%d", job_rec.start_time, tostring(job_rec.partition), tostring(job_rec.qos),
                                      tostring(job_rec.account), job_rec.total_cpus or 0, job_rec.start_time - (job_rec.submit_time or job_rec.start_time)))
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/queue_wait.csv"` | start_epoch,partition,qos,account,cpus,wait_seconds |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED | writes "1798815600,batch,normal,physics,64,3600" to /var/log/slurm/queue_wait.csv |
| event "job finish", job in state CANCELLED | writes nothing to /var/log/slurm/queue_wait.csv |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
