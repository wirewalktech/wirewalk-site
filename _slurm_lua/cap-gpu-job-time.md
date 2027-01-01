---
layout: script
title: "Cap time limits for GPU jobs"
seo_title: "Cap time limits for GPU jobs - Slurm job_submit.lua"
description: "Apply a shorter maximum walltime to jobs that request GPUs than to CPU-only jobs in the same partition, so scarce accelerators turn over."
summary: "Apply a shorter maximum walltime to jobs that request GPUs than to CPU-only jobs in the same partition, so scarce accelerators turn over."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-gpu-job-time.lua"
download: /assets/slurm-lua/cap-gpu-job-time.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap time limits for gpu jobs", "slurm gpu requests", "cap gpu job time"]
related:
  - { slug: require-time-limit-gpu, title: "Require a time limit on GPU jobs" }
  - { slug: block-exclusive-on-gpu-partition, title: "Reject --exclusive on shared GPU partitions" }
  - { slug: block-gpu-frequency-requests, title: "Block --gpu-freq requests" }
  - { slug: route-gpu-type-to-partition, title: "Route GPU jobs to a partition by GPU model" }
  - { slug: cap-time-limit, title: "Cap Slurm job time limits cluster-wide" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-gpu-job-time.lua](/assets/slurm-lua/cap-gpu-job-time.lua){: .download-link} 77 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-gpu-job-time.lua
  Cap time limits for GPU jobs

  Apply a shorter maximum walltime to jobs that request GPUs than to
  CPU-only jobs in the same partition, so scarce accelerators turn over.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpu-job-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPU_MINUTES = 1440 -- minutes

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

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_GPU_MINUTES) then
    return reject("GPU jobs are limited to %s. Checkpoint and resubmit for longer runs.", fmt_time(MAX_GPU_MINUTES))
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  local tres = job_desc.tres_per_node or job_rec.tres_per_node or job_rec.tres_per_job
  local t = job_desc.time_limit
  if tres ~= nil and tres:find("gpu", 1, true) and t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_GPU_MINUTES) then
    return reject("GPU jobs are limited to %s.", fmt_time(MAX_GPU_MINUTES))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_GPU_MINUTES` | `1440` | minutes |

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
| tres_per_job = "gres/gpu:1"; time_limit = 2000 | rejected (slurm.ERROR) |
| tres_per_job = "gres/gpu:1"; time_limit = 1440 | accepted |
| time_limit = 9000 | accepted |
| time_limit = 2000; as `scontrol update` of a job with tres_per_node="gres/gpu:1" | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
