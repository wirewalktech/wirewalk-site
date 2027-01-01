---
layout: script
title: "Keep scrontab jobs small and short"
seo_title: "Keep scrontab jobs small and short - Slurm job_submit.lua"
description: "Apply size and time limits to jobs created by scrontab. Recurring jobs are meant for light housekeeping, and a large one repeats its cost every time it fires."
summary: "Apply size and time limits to jobs created by scrontab. Recurring jobs are meant for light housekeeping, and a large one repeats its cost every time it fires."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-scrontab-jobs.lua"
download: /assets/slurm-lua/restrict-scrontab-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua keep scrontab jobs small and short", "slurm containers, burst buffers and special flags", "restrict scrontab jobs"]
related:
  - { slug: block-het-jobs, title: "Block heterogeneous jobs" }
  - { slug: default-no-requeue, title: "Make jobs non-requeueable unless asked" }
  - { slug: block-immediate-option, title: "Block --immediate on batch partitions" }
  - { slug: block-acctg-freq, title: "Block user changes to accounting sample rates" }
  - { slug: reject-small-jobs-in-large-partition, title: "Keep small jobs out of the large-job partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-scrontab-jobs.lua](/assets/slurm-lua/restrict-scrontab-jobs.lua){: .download-link} 59 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-scrontab-jobs.lua
  Keep scrontab jobs small and short

  Apply size and time limits to jobs created by scrontab. Recurring jobs are
  meant for light housekeeping, and a large one repeats its cost every time
  it fires.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-scrontab-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CPUS = 4
local MAX_MINUTES = 60

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

local function check(job_desc, part_list, uid, job_rec)
  if not job_desc.cron_job then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("scrontab jobs are limited to %d CPUs.", MAX_CPUS)
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_MINUTES then
    return reject("scrontab jobs must set a time limit of %d minutes or less (#SCRON -t).", MAX_MINUTES)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_CPUS` | `4` |  |
| `MAX_MINUTES` | `60` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| cron_job = true; num_tasks = 64; time_limit = 10 | rejected (slurm.ERROR) |
| cron_job = true | rejected (slurm.ERROR) |
| cron_job = true; time_limit = 30 | accepted |
| num_tasks = 64 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
