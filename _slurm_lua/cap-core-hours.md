---
layout: script
title: "Cap core-hours per Slurm job"
seo_title: "Cap core-hours per Slurm job (job_submit.lua)"
description: "Limit CPUs multiplied by walltime for one job. Stops a single submission from being able to burn a large share of an allocation before anyone notices."
summary: "Limit CPUs multiplied by walltime for one job. Stops a single submission from being able to burn a large share of an allocation before anyone notices."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-core-hours.lua"
download: /assets/slurm-lua/cap-core-hours.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap core-hours per slurm job", "slurm walltime and time limits", "cap core hours"]
related:
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
  - { slug: limit-begin-time-horizon, title: "Limit how far ahead --begin can defer a job" }
  - { slug: cli-show-core-hours, title: "Show the core-hours a job could consume" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-core-hours.lua](/assets/slurm-lua/cap-core-hours.lua){: .download-link} 57 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-core-hours.lua
  Cap core-hours per Slurm job

  Limit CPUs multiplied by walltime for one job. Stops a single submission
  from being able to burn a large share of an allocation before anyone
  notices.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-core-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CORE_HOURS = 50000 -- per job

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
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE then return slurm.SUCCESS end
  local core_hours = cpu_count(job_desc) * t / 60
  if core_hours > MAX_CORE_HOURS then
    return reject("This job could use %d core-hours; the per-job limit is %d.",
                  math.floor(core_hours), MAX_CORE_HOURS)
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
| `MAX_CORE_HOURS` | `50000` | per job |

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
| num_tasks = 1024; time_limit = 2940 | rejected (slurm.ERROR) |
| num_tasks = 1024; time_limit = 600 | accepted |
| num_tasks = 64; cpus_per_task = 16; time_limit = 2940 | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Node-based requests (-N 10 with no task count) are counted as one CPU. Combine with a node-hour cap.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
