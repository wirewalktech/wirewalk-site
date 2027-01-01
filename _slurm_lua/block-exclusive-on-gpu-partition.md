---
layout: script
title: "Reject --exclusive on shared GPU partitions"
seo_title: "Reject --exclusive on shared GPU partitions (job_submit.lua)"
description: "Refuse --exclusive in GPU partitions. A one-GPU job with --exclusive takes every GPU in the node while using one."
summary: "Refuse --exclusive in GPU partitions. A one-GPU job with --exclusive takes every GPU in the node while using one."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-exclusive-on-gpu-partition.lua"
download: /assets/slurm-lua/block-exclusive-on-gpu-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject --exclusive on shared gpu partitions", "slurm gpu requests", "block exclusive on gpu partition"]
related:
  - { slug: block-gpu-frequency-requests, title: "Block --gpu-freq requests" }
  - { slug: route-gpu-type-to-partition, title: "Route GPU jobs to a partition by GPU model" }
  - { slug: reject-mixed-gpu-options, title: "Reject jobs mixing several GPU options" }
  - { slug: assign-qos-to-gpu-jobs, title: "Assign a GPU QOS to jobs that request GPUs" }
  - { slug: reject-mem-zero, title: "Reject --mem=0 on shared partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-exclusive-on-gpu-partition.lua](/assets/slurm-lua/block-exclusive-on-gpu-partition.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-exclusive-on-gpu-partition.lua
  Reject --exclusive on shared GPU partitions

  Refuse --exclusive in GPU partitions. A one-GPU job with --exclusive takes
  every GPU in the node while using one.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-exclusive-on-gpu-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITIONS = { gpu = true } -- shared GPU partitions

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  if job_desc.shared ~= slurm.JOB_SHARED_NONE then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if GPU_PARTITIONS[name] then
      return reject("--exclusive is not allowed in partition %s. Request the GPUs you need instead.", name)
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
| `GPU_PARTITIONS` | `{ gpu = true }` | shared GPU partitions |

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
| partition = "gpu"; shared = 0 | rejected (slurm.ERROR) |
| partition = "gpu" | accepted |
| partition = "batch"; shared = 0 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
