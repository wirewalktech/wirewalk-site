---
layout: script
title: "Add wait and run time to the admin comment"
seo_title: "Add wait and run time to the admin comment - Slurm jobcomp.lua"
description: "Write queue wait and run time into each finished job's admin comment, where it is stored with the accounting record and shows up in sacct without any..."
summary: "Write queue wait and run time into each finished job's admin comment, where it is stored with the accounting record and shows up in sacct without any extra tooling."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-tag-admin-comment.lua"
download: /assets/slurm-lua/jobcomp-tag-admin-comment.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua add wait and run time to the admin comment", "slurm job completion records", "jobcomp tag admin comment"]
related:
  - { slug: jobcomp-queue-wait-log, title: "Log queue wait time per job" }
  - { slug: jobcomp-spool-failure-notices, title: "Spool failed-job notices for an external mailer" }
  - { slug: jobcomp-requeue-counter, title: "Flag jobs that keep getting requeued" }
  - { slug: jobcomp-prometheus-textfile, title: "Export job completion counters for Prometheus" }
  - { slug: cap-switch-wait, title: "Cap --switches count and wait time" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-tag-admin-comment.lua](/assets/slurm-lua/jobcomp-tag-admin-comment.lua){: .download-link} 36 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-tag-admin-comment.lua
  Add wait and run time to the admin comment

  Write queue wait and run time into each finished job's admin comment,
  where it is stored with the accounting record and shows up in sacct
  without any extra tooling.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-tag-admin-comment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Run time in seconds, 0 for jobs that never started.
local function elapsed_of(job_rec)
  local start, finish = job_rec.start_time or 0, job_rec.end_time or 0
  if start <= 0 or finish < start then return 0 end
  return finish - start
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local wait = 0
  if (job_rec.start_time or 0) > 0 then wait = job_rec.start_time - (job_rec.submit_time or job_rec.start_time) end
  local tag = string.format("wait_s=%d run_s=%d", wait, elapsed_of(job_rec))
  if job_rec.admin_comment ~= nil and job_rec.admin_comment ~= "" then tag = job_rec.admin_comment .. " " .. tag end
  job_rec.admin_comment = tag
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED | admin_comment = "wait_s=3600 run_s=3600" |
| event "job finish", job in state COMPLETED, admin_comment = "policy=1" | admin_comment = "policy=1 wait_s=3600 run_s=3600" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.
- admin_comment is the one job field a jobcomp.lua script may set. Everything else in the job record is read-only.

{% endraw %}
