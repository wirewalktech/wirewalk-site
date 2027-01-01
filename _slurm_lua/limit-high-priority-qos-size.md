---
layout: script
title: "Limit the size of jobs in a high-priority QOS"
seo_title: "Limit the size of jobs in a high-priority QOS (job_submit.lua)"
description: "Accept the high-priority QOS only for jobs under a CPU and time ceiling, so the fast lane stays fast and cannot be used to jump the queue with large..."
summary: "Accept the high-priority QOS only for jobs under a CPU and time ceiling, so the fast lane stays fast and cannot be used to jump the queue with large production runs."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "limit-high-priority-qos-size.lua"
download: /assets/slurm-lua/limit-high-priority-qos-size.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit the size of jobs in a high-priority qos", "slurm accounts, qos and wckeys", "limit high priority qos size"]
related:
  - { slug: require-comment-for-urgent-qos, title: "Require a justification for the urgent QOS" }
  - { slug: account-from-workdir, title: "Derive the account from the project directory" }
  - { slug: require-account-matches-workdir, title: "Require the account to match the project directory" }
  - { slug: preemptible-qos-requires-requeue, title: "Make jobs in the preemptible QOS requeueable" }
  - { slug: route-array-jobs, title: "Route job arrays to a high-throughput partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download limit-high-priority-qos-size.lua](/assets/slurm-lua/limit-high-priority-qos-size.lua){: .download-link} 64 lines, Lua 5.1 to 5.4.

```lua
--[[
  limit-high-priority-qos-size.lua
  Limit the size of jobs in a high-priority QOS

  Accept the high-priority QOS only for jobs under a CPU and time ceiling,
  so the fast lane stays fast and cannot be used to jump the queue with
  large production runs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/limit-high-priority-qos-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FAST_QOS = "high"
local MAX_CPUS = 64
local MAX_MINUTES = 120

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
  if job_desc.qos ~= FAST_QOS then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("QOS %s is limited to %d CPUs.", FAST_QOS, MAX_CPUS)
  end
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_MINUTES then
    return reject("QOS %s needs --time of %d minutes or less.", FAST_QOS, MAX_MINUTES)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  if (job_desc.qos or job_rec.qos) == FAST_QOS and job_desc.time_limit ~= slurm.NO_VAL and
     (job_desc.time_limit == slurm.INFINITE or job_desc.time_limit > MAX_MINUTES) then
    return reject("QOS %s needs --time of %d minutes or less.", FAST_QOS, MAX_MINUTES)
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `FAST_QOS` | `"high"` |  |
| `MAX_CPUS` | `64` |  |
| `MAX_MINUTES` | `120` |  |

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
| qos = "high"; num_tasks = 128; time_limit = 60 | rejected (slurm.ERROR) |
| qos = "high"; time_limit = 600 | rejected (slurm.ERROR) |
| qos = "high" | rejected (slurm.ERROR) |
| qos = "high"; num_tasks = 8; time_limit = 60 | accepted |
| qos = "normal"; num_tasks = 999 | accepted |
| time_limit = 600; as `scontrol update` of a job with qos="high" | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 6 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
