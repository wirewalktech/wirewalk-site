---
layout: script
title: "Send GPU jobs to the GPU partition automatically"
seo_title: "Send GPU jobs to the GPU partition automatically"
description: "When a job asks for GPUs and names no partition, set the GPU partition for it. Users get working GPU jobs without having to know the partition layout."
summary: "When a job asks for GPUs and names no partition, set the GPU partition for it. Users get working GPU jobs without having to know the partition layout."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-gpu-jobs-to-gpu-partition.lua"
download: /assets/slurm-lua/route-gpu-jobs-to-gpu-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua send gpu jobs to the gpu partition automatically", "slurm gpu requests", "route gpu jobs to gpu partition"]
related:
  - { slug: cap-gpus-per-node, title: "Cap GPUs requested per node" }
  - { slug: cap-gpus-per-job, title: "Cap total GPUs per Slurm job" }
  - { slug: default-cpus-per-gpu, title: "Set default CPUs per GPU" }
  - { slug: cap-cpus-per-gpu, title: "Cap CPUs per GPU on GPU jobs" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-gpu-jobs-to-gpu-partition.lua](/assets/slurm-lua/route-gpu-jobs-to-gpu-partition.lua){: .download-link} 63 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-gpu-jobs-to-gpu-partition.lua
  Send GPU jobs to the GPU partition automatically

  When a job asks for GPUs and names no partition, set the GPU partition for
  it. Users get working GPU jobs without having to know the partition
  layout.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-gpu-jobs-to-gpu-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPU_PARTITION = "gpu" -- partition for jobs that request GPUs

-- Line in the slurmctld log.
local function info(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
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

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) > 0 and job_desc.partition == nil then
    job_desc.partition = GPU_PARTITION
    info("job_submit: routed GPU job from uid %d to %s", uid, GPU_PARTITION)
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
| `GPU_PARTITION` | `"gpu"` | partition for jobs that request GPUs |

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
| tres_per_job = "gres/gpu:2" | accepted; partition = "gpu" |
| tres_per_job = "gres/gpu:2"; partition = "debug" | accepted; partition = "debug" |
| a request with nothing set | accepted; partition left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
