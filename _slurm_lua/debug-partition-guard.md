---
layout: script
title: "Keep the debug partition for small test jobs"
seo_title: "Keep the debug partition for small test jobs (job_submit.lua)"
description: "Reject arrays, large task counts and held-open jobs in the debug partition so it stays free for the quick tests it exists for."
summary: "Reject arrays, large task counts and held-open jobs in the debug partition so it stays free for the quick tests it exists for."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "debug-partition-guard.lua"
download: /assets/slurm-lua/debug-partition-guard.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua keep the debug partition for small test jobs", "slurm partition routing", "debug partition guard"]
related:
  - { slug: route-exclusive-jobs, title: "Route --exclusive jobs to the whole-node partition" }
  - { slug: pick-partition-by-walltime-fit, title: "Pick the first partition whose MaxTime fits the job" }
  - { slug: require-explicit-partition, title: "Require every job to name a partition" }
  - { slug: add-scavenger-partition, title: "Add a preemptible partition to requeueable jobs" }
  - { slug: reject-small-jobs-in-large-partition, title: "Keep small jobs out of the large-job partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download debug-partition-guard.lua](/assets/slurm-lua/debug-partition-guard.lua){: .download-link} 69 lines, Lua 5.1 to 5.4.

```lua
--[[
  debug-partition-guard.lua
  Keep the debug partition for small test jobs

  Reject arrays, large task counts and held-open jobs in the debug partition
  so it stays free for the quick tests it exists for.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/debug-partition-guard/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEBUG = "debug" -- partition name
local MAX_CPUS = 32 -- largest job accepted there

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

-- True when the request names the given partition (alone or in a list).
local function in_partition(job_desc, wanted)
  if job_desc.partition == nil then return false end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    if name == wanted then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if not in_partition(job_desc, DEBUG) then return slurm.SUCCESS end
  if job_desc.array_inx ~= nil then
    return reject("Job arrays are not allowed in partition %s.", DEBUG)
  end
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("Partition %s is limited to %d CPUs per job.", DEBUG, MAX_CPUS)
  end
  if job_desc.dependency ~= nil then
    return reject("Jobs with dependencies are not allowed in partition %s.", DEBUG)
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
| `DEBUG` | `"debug"` | partition name |
| `MAX_CPUS` | `32` | largest job accepted there |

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
| partition = "debug"; array_inx = "1-5" | rejected (slurm.ERROR) |
| partition = "debug"; num_tasks = 64 | rejected (slurm.ERROR) |
| partition = "debug"; dependency = "afterok:1" | rejected (slurm.ERROR) |
| partition = "debug"; num_tasks = 4 | accepted |
| partition = "batch"; array_inx = "1-5" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
