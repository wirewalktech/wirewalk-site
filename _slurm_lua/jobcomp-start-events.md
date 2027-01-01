---
layout: script
title: "Log job start events"
seo_title: "Log job start events - Slurm jobcomp.lua"
description: "Log a line when each job starts, using the optional job start event. Useful for live dashboards that need to know what just began, not only what ended."
summary: "Log a line when each job starts, using the optional job start event. Useful for live dashboards that need to know what just began, not only what ended."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-start-events.lua"
download: /assets/slurm-lua/jobcomp-start-events.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua log job start events", "slurm job completion records", "jobcomp start events"]
related:
  - { slug: jobcomp-hold-release-audit, title: "Audit job hold and release events" }
  - { slug: jobcomp-text-log, title: "Write a one-line text record per finished job" }
  - { slug: jobcomp-jsonl, title: "Write finished jobs as JSON lines" }
  - { slug: jobcomp-csv, title: "Write finished jobs to a CSV file" }
  - { slug: drop-begin-mail-for-short-jobs, title: "Skip start notifications for short jobs" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-start-events.lua](/assets/slurm-lua/jobcomp-start-events.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-start-events.lua
  Log job start events

  Log a line when each job starts, using the optional job start event.
  Useful for live dashboards that need to know what just began, not only
  what ended.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-start-events/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/job_events.log"

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event == "job start" then
    append_line(LOG_FILE, string.format("%s START job=%d user=%s partition=%s nodes=%s cpus=%d", os.date("%Y-%m-%dT%H:%M:%S", job_rec.start_time),
                                        job_rec.job_id, tostring(job_rec.user_name), tostring(job_rec.partition), tostring(job_rec.nodes), job_rec.total_cpus or 0))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/job_events.log"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job start", job in state COMPLETED | writes "START job=4242 user=alice partition=batch nodes=node[001-002] cpus=64" to /var/log/slurm/job_events.log |
| event "job finish", job in state COMPLETED | writes nothing to /var/log/slurm/job_events.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.
- Start events are delivered only with JobCompParams=enable_job_start.

{% endraw %}
