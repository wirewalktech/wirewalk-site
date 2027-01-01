---
layout: script
title: "Let only short CPU jobs onto GPU partitions"
seo_title: "Let only short CPU jobs onto GPU partitions (job_submit.lua)"
description: "Allow CPU-only jobs in a GPU partition when they are short enough to be harmless, and reject longer ones."
summary: "Allow CPU-only jobs in a GPU partition when they are short enough to be harmless, and reject longer ones. Keeps GPU nodes busy during quiet periods without blocking GPU work for long."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "allow-short-cpu-jobs-on-gpu-nodes.lua"
download: /assets/slurm-lua/allow-short-cpu-jobs-on-gpu-nodes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua let only short cpu jobs onto gpu partitions", "slurm gpu requests", "allow short cpu jobs on gpu nodes"]
related:
  - { slug: reject-gpu-count-zero, title: "Reject GPU requests with a count of zero" }
  - { slug: require-gpu-in-gpu-partition, title: "Require a GPU request in GPU partitions" }
  - { slug: block-gpu-outside-gpu-partition, title: "Reject GPU requests outside GPU partitions" }
  - { slug: route-gpu-jobs-to-gpu-partition, title: "Send GPU jobs to the GPU partition automatically" }
  - { slug: require-mem-on-shared-partitions, title: "Require --mem only on shared partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download allow-short-cpu-jobs-on-gpu-nodes.lua](/assets/slurm-lua/allow-short-cpu-jobs-on-gpu-nodes.lua){: .download-link} 80 lines, Lua 5.1 to 5.4.

```lua
--[[
  allow-short-cpu-jobs-on-gpu-nodes.lua
  Let only short CPU jobs onto GPU partitions

  Allow CPU-only jobs in a GPU partition when they are short enough to be
  harmless, and reject longer ones. Keeps GPU nodes busy during quiet
  periods without blocking GPU work for long.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/allow-short-cpu-jobs-on-gpu-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITIONS = { gpu = true } -- partitions this applies to
local MAX_CPU_ONLY_MINUTES = 60 -- longest CPU-only job allowed there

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

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) > 0 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if GPU_PARTITIONS[name] then
      local t = job_desc.time_limit
      if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_CPU_ONLY_MINUTES then
        return reject("CPU-only jobs in %s must set --time of %d minutes or less.", name, MAX_CPU_ONLY_MINUTES)
      end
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
| `GPU_PARTITIONS` | `{ gpu = true }` | partitions this applies to |
| `MAX_CPU_ONLY_MINUTES` | `60` | longest CPU-only job allowed there |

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
| partition = "gpu"; time_limit = 120 | rejected (slurm.ERROR) |
| partition = "gpu"; time_limit = 30 | accepted |
| partition = "gpu" | rejected (slurm.ERROR) |
| partition = "gpu"; time_limit = 999; tres_per_job = "gres/gpu:1" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
