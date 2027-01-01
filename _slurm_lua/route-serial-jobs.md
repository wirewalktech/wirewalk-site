---
layout: script
title: "Route single-core jobs to a serial partition"
seo_title: "Route single-core jobs to a serial partition (job_submit.lua)"
description: "Send one-task, one-CPU, one-node jobs to a partition of shared nodes when the user names none, keeping them from nibbling at nodes reserved for parallel work."
summary: "Send one-task, one-CPU, one-node jobs to a partition of shared nodes when the user names none, keeping them from nibbling at nodes reserved for parallel work."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-serial-jobs.lua"
download: /assets/slurm-lua/route-serial-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua route single-core jobs to a serial partition", "slurm partition routing", "route serial jobs"]
related:
  - { slug: route-array-jobs, title: "Route job arrays to a high-throughput partition" }
  - { slug: debug-partition-guard, title: "Keep the debug partition for small test jobs" }
  - { slug: route-exclusive-jobs, title: "Route --exclusive jobs to the whole-node partition" }
  - { slug: pick-partition-by-walltime-fit, title: "Pick the first partition whose MaxTime fits the job" }
  - { slug: route-gpu-type-to-partition, title: "Route GPU jobs to a partition by GPU model" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-serial-jobs.lua](/assets/slurm-lua/route-serial-jobs.lua){: .download-link} 75 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-serial-jobs.lua
  Route single-core jobs to a serial partition

  Send one-task, one-CPU, one-node jobs to a partition of shared nodes when
  the user names none, keeping them from nibbling at nodes reserved for
  parallel work.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-serial-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SERIAL_PARTITION = "debug" -- shared partition for one-core jobs

-- Count GPUs in one TRES string such as "gres/gpu:2" or "gres/gpu:a100:4,gres/tmp:1".
local function gpus_in(tres)
  local total = 0
  if tres == nil then return 0 end
  for item in string.gmatch(tres, "[^,]+") do
    if item:match("^gres/gpu") or item:match("^gpu") then
      total = total + (tonumber(item:match("[:=](%d+)$")) or 1)
    end
  end
  return total
end

-- GPUs requested per node, per job, per task or per socket, whichever the
-- user used. Returns 0 for a CPU-only job. The figure is per unit, not a
-- job total.
local function gpu_count(job_desc)
  return math.max(gpus_in(job_desc.tres_per_node), gpus_in(job_desc.tres_per_job),
                  gpus_in(job_desc.tres_per_task), gpus_in(job_desc.tres_per_socket))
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

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  if cpu_count(job_desc) == 1 and node_count(job_desc) == 1 and gpu_count(job_desc) == 0 then
    job_desc.partition = SERIAL_PARTITION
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
| `SERIAL_PARTITION` | `"debug"` | shared partition for one-core jobs |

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
| a request with nothing set | accepted; partition = "debug" |
| num_tasks = 8 | accepted; partition left unset |
| tres_per_job = "gres/gpu:1" | accepted; partition left unset |
| partition = "batch" | accepted; partition = "batch" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
