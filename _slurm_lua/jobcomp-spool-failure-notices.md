---
layout: script
title: "Spool failed-job notices for an external mailer"
seo_title: "Spool failed-job notices for an external mailer (jobcomp.lua)"
description: "Drop a small file per failed job into a spool directory for a separate service to turn into a ticket, chat message or email."
summary: "Drop a small file per failed job into a spool directory for a separate service to turn into a ticket, chat message or email. Notification work stays out of the controller."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-spool-failure-notices.lua"
download: /assets/slurm-lua/jobcomp-spool-failure-notices.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua spool failed-job notices for an external mailer", "slurm job completion records", "jobcomp spool failure notices"]
related:
  - { slug: jobcomp-requeue-counter, title: "Flag jobs that keep getting requeued" }
  - { slug: jobcomp-prometheus-textfile, title: "Export job completion counters for Prometheus" }
  - { slug: jobcomp-user-failure-streak, title: "Warn about users with a streak of failed jobs" }
  - { slug: jobcomp-large-job-log, title: "Log the completion of large jobs" }
  - { slug: epilogslurmctld-notify-webhook, title: "Post failed jobs to a chat webhook" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-spool-failure-notices.lua](/assets/slurm-lua/jobcomp-spool-failure-notices.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-spool-failure-notices.lua
  Spool failed-job notices for an external mailer

  Drop a small file per failed job into a spool directory for a separate
  service to turn into a ticket, chat message or email. Notification work
  stays out of the controller.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-spool-failure-notices/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SPOOL = "/var/spool/slurm/notices"
local NOTIFY = { FAILED = true, TIMEOUT = true, OUT_OF_MEMORY = true, NODE_FAIL = true }

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
end

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local state = state_name(job_rec.job_state)
  if not NOTIFY[state] then return slurm.SUCCESS end
  local fh = io.open(string.format("%s/%d.notice", SPOOL, job_rec.job_id), "w")
  if fh == nil then
    slurm.log_error("jobcomp: cannot write to %s", SPOOL)
    return slurm.SUCCESS
  end
  fh:write(string.format("job_id=%d\nuser=%s\nstate=%s\nname=%s\nwork_dir=%s\nstdout=%s\n", job_rec.job_id, tostring(job_rec.user_name),
                         state, tostring(job_rec.name), tostring(job_rec.work_dir), tostring(job_rec.std_out)))
  fh:close()
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SPOOL` | `"/var/spool/slurm/notices"` |  |
| `NOTIFY` | `{ FAILED = true, TIMEOUT = true, OUT_OF_MEMORY = true, NODE…` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state OUT_OF_MEMORY | writes "state=OUT_OF_MEMORY" to /var/spool/slurm/notices/4242.notice |
| event "job finish", job in state COMPLETED | writes nothing to /var/spool/slurm/notices/4242.notice |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
