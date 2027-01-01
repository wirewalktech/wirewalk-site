---
layout: script
title: "Cap GPU-hours per Slurm job"
seo_title: "Cap GPU-hours per Slurm job (job_submit.lua)"
description: "Limit GPUs multiplied by walltime for a single job. Long single-GPU jobs and short multi-GPU jobs both pass; week-long eight-GPU jobs do not."
summary: "Limit GPUs multiplied by walltime for a single job. Long single-GPU jobs and short multi-GPU jobs both pass; week-long eight-GPU jobs do not."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-gpu-hours.lua"
download: /assets/slurm-lua/cap-gpu-hours.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap gpu-hours per slurm job", "slurm walltime and time limits", "cap gpu hours"]
related:
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
  - { slug: cap-time-limit, title: "Cap Slurm job time limits cluster-wide" }
  - { slug: clamp-time-limit, title: "Lower oversized time limits instead of rejecting" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
  - { slug: defer-large-jobs-to-night, title: "Start large jobs only outside working hours" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-gpu-hours.lua](/assets/slurm-lua/cap-gpu-hours.lua){: .download-link} 75 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-gpu-hours.lua
  Cap GPU-hours per Slurm job

  Limit GPUs multiplied by walltime for a single job. Long single-GPU jobs
  and short multi-GPU jobs both pass; week-long eight-GPU jobs do not.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpu-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPU_HOURS = 192 -- per job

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

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  local gpus = gpu_count(job_desc)
  if gpus == 0 or t == slurm.NO_VAL then return slurm.SUCCESS end
  if t == slurm.INFINITE then return reject("GPU jobs need a real time limit.") end
  if job_desc.tres_per_node ~= nil then gpus = gpus * node_count(job_desc) end
  local gpu_hours = gpus * t / 60
  if gpu_hours > MAX_GPU_HOURS then
    return reject("This job asks for %d GPU-hours; the per-job limit is %d.", math.floor(gpu_hours), MAX_GPU_HOURS)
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
| `MAX_GPU_HOURS` | `192` | per job |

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
| tres_per_node = "gres/gpu:8"; time_limit = 1500 | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:1"; time_limit = 10080 | accepted |
| tres_per_node = "gres/gpu:2"; min_nodes = 4; time_limit = 1500 | rejected (slurm.ERROR) |
| time_limit = 99999 | accepted |
| tres_per_job = "gres/gpu:4"; time_limit = INFINITE | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Per-task GPU requests are counted per task unit, not multiplied by the task count.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
