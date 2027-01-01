---
layout: script
title: "Cap total CPUs per Slurm job"
seo_title: "Cap total CPUs per Slurm job (job_submit.lua)"
description: "Reject jobs whose task count times CPUs per task is above a per-job ceiling. A plain per-job size limit for sites that do not want to manage MaxTRES on..."
summary: "Reject jobs whose task count times CPUs per task is above a per-job ceiling. A plain per-job size limit for sites that do not want to manage MaxTRES on every QOS."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-total-cpus.lua"
download: /assets/slurm-lua/cap-total-cpus.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap total cpus per slurm job", "slurm cpu, task and node counts", "cap total cpus"]
related:
  - { slug: cap-node-count, title: "Cap the number of nodes per Slurm job" }
  - { slug: default-no-hyperthreads, title: "Default jobs to one thread per core" }
  - { slug: require-fixed-node-count, title: "Reject node ranges such as -N 2-8" }
  - { slug: reject-fewer-tasks-than-nodes, title: "Reject jobs with fewer tasks than nodes" }
  - { slug: cap-array-total-cpus, title: "Cap total CPUs across a job array" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-total-cpus.lua](/assets/slurm-lua/cap-total-cpus.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-total-cpus.lua
  Cap total CPUs per Slurm job

  Reject jobs whose task count times CPUs per task is above a per-job
  ceiling. A plain per-job size limit for sites that do not want to manage
  MaxTRES on every QOS.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-total-cpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CPUS = 2048 -- per job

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
  local cpus = cpu_count(job_desc)
  if cpus > MAX_CPUS then
    return reject("This job asks for %d CPUs; the per-job limit is %d.", cpus, MAX_CPUS)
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
| `MAX_CPUS` | `2048` | per job |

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
| num_tasks = 4096 | rejected (slurm.ERROR) |
| num_tasks = 512; cpus_per_task = 8 | rejected (slurm.ERROR) |
| min_cpus = 3000 | rejected (slurm.ERROR) |
| num_tasks = 2048 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
