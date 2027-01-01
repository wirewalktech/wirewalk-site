---
layout: script
title: "Audit job hold and release events"
seo_title: "Audit job hold and release events - Slurm jobcomp.lua"
description: "Record every hold and release with the job's owner and the state reason, giving an audit trail of who is holding what and why."
summary: "Record every hold and release with the job's owner and the state reason, giving an audit trail of who is holding what and why."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-hold-release-audit.lua"
download: /assets/slurm-lua/jobcomp-hold-release-audit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua audit job hold and release events", "slurm job completion records", "jobcomp hold release audit"]
related:
  - { slug: jobcomp-text-log, title: "Write a one-line text record per finished job" }
  - { slug: jobcomp-jsonl, title: "Write finished jobs as JSON lines" }
  - { slug: jobcomp-csv, title: "Write finished jobs to a CSV file" }
  - { slug: jobcomp-failed-jobs-log, title: "Log only jobs that did not complete cleanly" }
  - { slug: hold-large-jobs-for-review, title: "Hold very large jobs for administrator review" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-hold-release-audit.lua](/assets/slurm-lua/jobcomp-hold-release-audit.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-hold-release-audit.lua
  Audit job hold and release events

  Record every hold and release with the job's owner and the state reason,
  giving an audit trail of who is holding what and why.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-hold-release-audit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/hold_audit.log"

-- Append one line to a local file. Returns false when the file cannot be opened.
local function append_line(path, line)
  local fh = io.open(path, "a")
  if fh == nil then return false end
  fh:write(line, "\n")
  fh:close()
  return true
end

function slurm_jobcomp_log_record(job_rec, event)
  if event == "job hold" or event == "job release" then
    append_line(LOG_FILE, string.format("%s %s job=%d user=%s reason=%s priority=%d", os.date("%Y-%m-%dT%H:%M:%S"), event:upper():gsub(" ", "_"),
                                        job_rec.job_id, tostring(job_rec.user_name), tostring(job_rec.state_reason), job_rec.priority or 0))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/hold_audit.log"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job hold", job in state COMPLETED | writes "JOB_HOLD job=4242 user=alice reason=JobHeldAdmin priority=0" to /var/log/slurm/hold_audit.log |
| event "job finish", job in state COMPLETED | writes nothing to /var/log/slurm/hold_audit.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.
- Hold and release events need JobCompParams=enable_job_hold,enable_job_release.

{% endraw %}
