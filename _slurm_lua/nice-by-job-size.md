---
layout: script
title: "Scale nice value with job size"
seo_title: "Scale nice value with job size - Slurm job_submit.lua"
description: "Add a nice value proportional to the CPUs a job requests, nudging small jobs ahead. A blunt tool for sites that do not run the multifactor job-size factor."
summary: "Add a nice value proportional to the CPUs a job requests, nudging small jobs ahead. A blunt tool for sites that do not run the multifactor job-size factor."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "nice-by-job-size.lua"
download: /assets/slurm-lua/nice-by-job-size.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua scale nice value with job size", "slurm priority, nice and holds", "nice by job size"]
related:
  - { slug: nice-by-account, title: "Apply a nice value by charge account" }
  - { slug: site-factor-by-account, title: "Set the site priority factor by account" }
  - { slug: site-factor-short-jobs, title: "Boost short jobs with the site priority factor" }
  - { slug: hold-large-jobs-for-review, title: "Hold very large jobs for administrator review" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download nice-by-job-size.lua](/assets/slurm-lua/nice-by-job-size.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  nice-by-job-size.lua
  Scale nice value with job size

  Add a nice value proportional to the CPUs a job requests, nudging small
  jobs ahead. A blunt tool for sites that do not run the multifactor
  job-size factor.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-by-job-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CPUS_PER_POINT = 16 -- one nice point per this many CPUs
local MAX_NICE = 1000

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
  if job_desc.nice ~= slurm.NO_VAL then return slurm.SUCCESS end
  local nice = math.min(MAX_NICE, math.floor(cpu_count(job_desc) / CPUS_PER_POINT))
  if nice > 0 then job_desc.nice = slurm.NICE_OFFSET + nice end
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
| `CPUS_PER_POINT` | `16` | one nice point per this many CPUs |
| `MAX_NICE` | `1000` |  |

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
| num_tasks = 1600 | accepted; nice = 2147483748 |
| num_tasks = 4 | accepted; nice left unset |
| num_tasks = 999999 | accepted; nice = 2147484648 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
