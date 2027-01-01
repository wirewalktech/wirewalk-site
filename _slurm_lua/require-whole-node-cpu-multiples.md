---
layout: script
title: "Require whole-node CPU counts on exclusive partitions"
seo_title: "Require whole-node CPU counts on exclusive partitions"
description: "On partitions that allocate whole nodes, reject task counts that are not a multiple of the node's core count, so users see what they will be charged for."
summary: "On partitions that allocate whole nodes, reject task counts that are not a multiple of the node's core count, so users see what they will be charged for."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-whole-node-cpu-multiples.lua"
download: /assets/slurm-lua/require-whole-node-cpu-multiples.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require whole-node cpu counts on exclusive partitions", "slurm cpu, task and node counts", "require whole node cpu multiples"]
related:
  - { slug: cap-task-count, title: "Cap the number of tasks per job" }
  - { slug: warn-one-task-many-nodes, title: "Warn about multi-node jobs with a single task" }
  - { slug: cap-mincpus-per-node, title: "Cap --mincpus at the node core count" }
  - { slug: cap-cpus-per-task-by-partition, title: "Cap CPUs per task by partition" }
  - { slug: route-exclusive-jobs, title: "Route --exclusive jobs to the whole-node partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-whole-node-cpu-multiples.lua](/assets/slurm-lua/require-whole-node-cpu-multiples.lua){: .download-link} 68 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-whole-node-cpu-multiples.lua
  Require whole-node CPU counts on exclusive partitions

  On partitions that allocate whole nodes, reject task counts that are not a
  multiple of the node's core count, so users see what they will be charged
  for.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-whole-node-cpu-multiples/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WHOLE_NODE = { long = 64 } -- cores per node on whole-node partitions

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

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  local tasks = job_desc.num_tasks
  if tasks == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    local cores = WHOLE_NODE[name]
    if cores and cpu_count(job_desc) % cores ~= 0 then
      return reject("Partition %s allocates whole nodes of %d cores. Ask for a multiple of %d CPUs.", name, cores, cores)
    end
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
| `WHOLE_NODE` | `{ long = 64 }` | cores per node on whole-node partitions |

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
| partition = "long"; num_tasks = 100 | rejected (slurm.ERROR) |
| partition = "long"; num_tasks = 128 | accepted |
| partition = "long"; num_tasks = 16; cpus_per_task = 4 | accepted |
| partition = "batch"; num_tasks = 7 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
