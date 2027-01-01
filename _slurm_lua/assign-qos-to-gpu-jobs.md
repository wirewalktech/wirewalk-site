---
layout: script
title: "Assign a GPU QOS to jobs that request GPUs"
seo_title: "Assign a GPU QOS to jobs that request GPUs (job_submit.lua)"
description: "Put jobs that request GPUs under a dedicated QOS when the user chose none, so GPU limits and usage reporting live in one place."
summary: "Put jobs that request GPUs under a dedicated QOS when the user chose none, so GPU limits and usage reporting live in one place."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "assign-qos-to-gpu-jobs.lua"
download: /assets/slurm-lua/assign-qos-to-gpu-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua assign a gpu qos to jobs that request gpus", "slurm gpu requests", "assign qos to gpu jobs"]
related:
  - { slug: require-cpu-per-gpu, title: "Require at least one CPU per GPU" }
  - { slug: cap-gpus-by-account, title: "Cap GPUs per job by charge account" }
  - { slug: block-gpu-and-shard-together, title: "Reject jobs asking for both gpu and shard GRES" }
  - { slug: cap-shard-request, title: "Cap GPU shard requests per job" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download assign-qos-to-gpu-jobs.lua](/assets/slurm-lua/assign-qos-to-gpu-jobs.lua){: .download-link} 56 lines, Lua 5.1 to 5.4.

```lua
--[[
  assign-qos-to-gpu-jobs.lua
  Assign a GPU QOS to jobs that request GPUs

  Put jobs that request GPUs under a dedicated QOS when the user chose none,
  so GPU limits and usage reporting live in one place.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/assign-qos-to-gpu-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_QOS = "gpu" -- QOS that carries the GPU limits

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

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) > 0 and job_desc.qos == nil then
    job_desc.qos = GPU_QOS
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
| `GPU_QOS` | `"gpu"` | QOS that carries the GPU limits |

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
| tres_per_job = "gres/gpu:1" | accepted; qos = "gpu" |
| tres_per_job = "gres/gpu:1"; qos = "high" | accepted; qos = "high" |
| a request with nothing set | accepted; qos left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Every user's association must be allowed to use the QOS, or their GPU jobs will be rejected by accounting.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
