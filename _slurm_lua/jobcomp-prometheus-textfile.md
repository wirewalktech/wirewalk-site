---
layout: script
title: "Export job completion counters for Prometheus"
seo_title: "Export job completion counters for Prometheus (jobcomp.lua)"
description: "Keep per-state job counters in memory and rewrite a node_exporter textfile at intervals. Gives Prometheus finished-job rates by state and partition..."
summary: "Keep per-state job counters in memory and rewrite a node_exporter textfile at intervals. Gives Prometheus finished-job rates by state and partition without a separate exporter daemon."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: jobcomp
category_title: "Job completion records"
kind_label: "Slurm jobcomp/lua script"
code_language: lua
filename: "jobcomp-prometheus-textfile.lua"
download: /assets/slurm-lua/jobcomp-prometheus-textfile.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm jobcomp lua export job completion counters for prometheus", "slurm job completion records", "jobcomp prometheus textfile"]
related:
  - { slug: jobcomp-user-failure-streak, title: "Warn about users with a streak of failed jobs" }
  - { slug: jobcomp-large-job-log, title: "Log the completion of large jobs" }
  - { slug: jobcomp-start-events, title: "Log job start events" }
  - { slug: jobcomp-hold-release-audit, title: "Audit job hold and release events" }
  - { slug: taskprolog-omp-threads, title: "Export OMP_NUM_THREADS from the task's CPU count" }
---
{% raw %}
## Where it runs

This is a `jobcomp/lua` script. slurmctld calls `slurm_jobcomp_log_record(job_rec, event)` when a job finishes, and for start, queue, hold, release and requeue events when those are enabled in `JobCompParams`.

## The script

[Download jobcomp-prometheus-textfile.lua](/assets/slurm-lua/jobcomp-prometheus-textfile.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  jobcomp-prometheus-textfile.lua
  Export job completion counters for Prometheus

  Keep per-state job counters in memory and rewrite a node_exporter textfile
  at intervals. Gives Prometheus finished-job rates by state and partition
  without a separate exporter daemon.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-prometheus-textfile/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PROM_FILE = "/var/lib/node_exporter/textfile/slurm_jobcomp.prom"
local WRITE_EVERY = 20 -- rewrite the file after this many finished jobs

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
end

local counters, since_write = {}, 0

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local key = string.format('state="%s",partition="%s"', state_name(job_rec.job_state), tostring(job_rec.partition))
  counters[key] = (counters[key] or 0) + 1
  since_write = since_write + 1
  if since_write < WRITE_EVERY then return slurm.SUCCESS end
  since_write = 0
  local fh = io.open(PROM_FILE .. ".tmp", "w")
  if fh == nil then return slurm.SUCCESS end
  fh:write("# HELP slurm_jobs_finished_total Jobs finished since jobcomp.lua was loaded.\n# TYPE slurm_jobs_finished_total counter\n")
  for labels, count in pairs(counters) do
    fh:write(string.format("slurm_jobs_finished_total{%s} %d\n", labels, count))
  end
  fh:close()
  os.rename(PROM_FILE .. ".tmp", PROM_FILE)
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PROM_FILE` | `"/var/lib/node_exporter/textfile/slurm_jobcomp.prom"` |  |
| `WRITE_EVERY` | `20` | rewrite the file after this many finished jobs |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `jobcomp.lua`.
2. Set `JobCompType=jobcomp/lua` in `slurm.conf`. Add `JobCompParams=enable_job_start` (and the other `enable_job_*` flags) only if the script uses those events.
3. Restart slurmctld.
4. Create the output directory, owned by `SlurmUser`, and add it to logrotate.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| event "job finish", job in state COMPLETED; repeated 20 times | runs `os.rename /var/lib/node_exporter/textfile/slurm_jobcomp.prom.tmp /var/lib/nod…`; writes "slurm_jobs_finished_total{state="COMPLETED",partition="batch"} 20" to /var/lib/node_exporter/textfile/slurm_jobcomp.prom.tmp |
| event "job finish", job in state COMPLETED; repeated 3 times | completes without error |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.
- The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk.
- Counters restart from zero when slurmctld restarts, which Prometheus handles as a counter reset.

{% endraw %}
