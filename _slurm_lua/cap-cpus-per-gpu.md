---
layout: script
title: "Cap CPUs per GPU on GPU jobs"
seo_title: "Cap CPUs per GPU on GPU jobs - Slurm job_submit.lua"
description: "Reject GPU jobs that take more CPUs per GPU than the node's ratio. One job holding one GPU and every core strands the other GPUs in the node."
summary: "Reject GPU jobs that take more CPUs per GPU than the node's ratio. One job holding one GPU and every core strands the other GPUs in the node."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-cpus-per-gpu.lua"
download: /assets/slurm-lua/cap-cpus-per-gpu.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap cpus per gpu on gpu jobs", "slurm gpu requests", "cap cpus per gpu"]
related:
  - { slug: default-mem-per-gpu, title: "Set default memory per GPU" }
  - { slug: cap-mem-per-gpu, title: "Cap memory per GPU" }
  - { slug: require-gpu-type, title: "Require a GPU model in GPU requests" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-cpus-per-gpu.lua](/assets/slurm-lua/cap-cpus-per-gpu.lua){: .download-link} 77 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-cpus-per-gpu.lua
  Cap CPUs per GPU on GPU jobs

  Reject GPU jobs that take more CPUs per GPU than the node's ratio. One job
  holding one GPU and every core strands the other GPUs in the node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-cpus-per-gpu/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CPUS_PER_GPU = 16 -- node cores divided by node GPUs

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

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

local function check(job_desc, part_list, uid, job_rec)
  local gpus = gpu_count(job_desc)
  if gpus == 0 then return slurm.SUCCESS end
  local per_gpu = tonumber((job_desc.cpus_per_tres or ""):match("gres/gpu:(%d+)"))
  if per_gpu == nil then per_gpu = cpu_count(job_desc) / gpus end
  if per_gpu > MAX_CPUS_PER_GPU then
    return reject("%d CPUs per GPU requested; the limit is %d so that other GPUs in the node stay usable.",
                  math.ceil(per_gpu), MAX_CPUS_PER_GPU)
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
| `MAX_CPUS_PER_GPU` | `16` | node cores divided by node GPUs |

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
| tres_per_node = "gres/gpu:1"; cpus_per_task = 64 | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:4"; cpus_per_task = 64 | accepted |
| tres_per_job = "gres/gpu:1"; cpus_per_tres = "gres/gpu:32" | rejected (slurm.ERROR) |
| cpus_per_task = 128 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The CPU estimate uses tasks x cpus-per-task against GPUs per request unit, so multi-node layouts are approximate.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
