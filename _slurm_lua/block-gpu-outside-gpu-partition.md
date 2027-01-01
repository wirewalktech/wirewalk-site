---
layout: script
title: "Reject GPU requests outside GPU partitions"
seo_title: "Reject GPU requests outside GPU partitions (job_submit.lua)"
description: "Reject a GPU request aimed at a partition with no GPUs, and name the right partition. Otherwise the job pends with an unhelpful reason such as..."
summary: "Reject a GPU request aimed at a partition with no GPUs, and name the right partition. Otherwise the job pends with an unhelpful reason such as ReqNodeNotAvail."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-gpu-outside-gpu-partition.lua"
download: /assets/slurm-lua/block-gpu-outside-gpu-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject gpu requests outside gpu partitions", "slurm gpu requests", "block gpu outside gpu partition"]
related:
  - { slug: route-gpu-jobs-to-gpu-partition, title: "Send GPU jobs to the GPU partition automatically" }
  - { slug: cap-gpus-per-node, title: "Cap GPUs requested per node" }
  - { slug: cap-gpus-per-job, title: "Cap total GPUs per Slurm job" }
  - { slug: default-cpus-per-gpu, title: "Set default CPUs per GPU" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-gpu-outside-gpu-partition.lua](/assets/slurm-lua/block-gpu-outside-gpu-partition.lua){: .download-link} 85 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-gpu-outside-gpu-partition.lua
  Reject GPU requests outside GPU partitions

  Reject a GPU request aimed at a partition with no GPUs, and name the right
  partition. Otherwise the job pends with an unhelpful reason such as
  ReqNodeNotAvail.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-gpu-outside-gpu-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITIONS = { gpu = true } -- partitions that have GPUs
local GPU_PARTITION_NAMES = "gpu" -- shown to the user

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

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  local names = partitions_of(job_desc)
  if #names == 0 then names = { default_partition(part_list) } end
  for _, name in ipairs(names) do
    if GPU_PARTITIONS[name] then return slurm.SUCCESS end
  end
  return reject("GPUs are only available in: %s. Add -p to your submission.", GPU_PARTITION_NAMES)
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
| `GPU_PARTITIONS` | `{ gpu = true }` | partitions that have GPUs |
| `GPU_PARTITION_NAMES` | `"gpu"` | shown to the user |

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
| tres_per_node = "gres/gpu:1" | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:1"; partition = "gpu" | accepted |
| tres_per_task = "gres/gpu:1"; partition = "batch,gpu" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
