---
layout: script
title: "Write core-hours per account to daily files"
seo_title: "Write core-hours per account to daily files (jobcomp.lua)"
description: "Append core-hours for each finished job to a file named for the day, one line per job. Daily files are easy to sum, rotate and hand to a finance team."
summary: "Append core-hours for each finished job to a file named for the day, one line per job. Daily files are easy to sum, rotate and hand to a finance team."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-core-hours-daily.lua"
download: /assets/slurm-lua/jobcomp-core-hours-daily.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua write core-hours per account to daily files", "slurm job completion records", "jobcomp core hours daily"]
related:
  - { slug: jobcomp-walltime-accuracy, title: "Log how much of the time limit each job used" }
  - { slug: jobcomp-tag-admin-comment, title: "Add wait and run time to the admin comment" }
  - { slug: jobcomp-queue-wait-log, title: "Log queue wait time per job" }
  - { slug: jobcomp-spool-failure-notices, title: "Spool failed-job notices for an external mailer" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-core-hours-daily.lua](/assets/slurm-lua/jobcomp-core-hours-daily.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-core-hours-daily.lua
  Write core-hours per account to daily files

  Append core-hours for each finished job to a file named for the day, one
  line per job. Daily files are easy to sum, rotate and hand to a finance
  team.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-core-hours-daily/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DIRECTORY = "/var/log/slurm/usage"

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
  if event ~= "job finish" or elapsed_of(job_rec) == 0 then return slurm.SUCCESS end
  local path = string.format("%s/core-hours-%s.csv", DIRECTORY, os.date("%Y-%m-%d", job_rec.end_time))
  append_line(path, string.format("%s,%s,%d,%.2f", tostring(job_rec.account), tostring(job_rec.user_name), job_rec.job_id,
                                  (job_rec.total_cpus or 0) * elapsed_of(job_rec) / 3600))
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DIRECTORY` | `"/var/log/slurm/usage"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED | writes "physics,alice,4242,64.00" to /var/log/slurm/usage/core-hours-2027-01-01.csv |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.

{% endraw %}
