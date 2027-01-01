---
layout: script
title: "Set default memory per GPU"
seo_title: "Set default memory per GPU - Slurm job_submit.lua"
description: "Give GPU jobs a default --mem-per-gpu when they ask for no memory at all, sized to the node's memory-to-GPU ratio."
summary: "Give GPU jobs a default --mem-per-gpu when they ask for no memory at all, sized to the node's memory-to-GPU ratio."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-mem-per-gpu.lua"
download: /assets/slurm-lua/default-mem-per-gpu.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set default memory per gpu", "slurm gpu requests", "default mem per gpu"]
related:
  - { slug: cap-mem-per-gpu, title: "Cap memory per GPU" }
  - { slug: require-gpu-type, title: "Require a GPU model in GPU requests" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-mem-per-gpu.lua](/assets/slurm-lua/default-mem-per-gpu.lua){: .download-link} 67 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-mem-per-gpu.lua
  Set default memory per GPU

  Give GPU jobs a default --mem-per-gpu when they ask for no memory at all,
  sized to the node's memory-to-GPU ratio.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-mem-per-gpu/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MB_PER_GPU = 60000 -- node memory divided by node GPUs, in MB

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

-- Memory request in MB as (amount, per_cpu). Returns nil when no memory
-- was requested.
local function mem_mb(job_desc)
  local per_cpu = job_desc.min_mem_per_cpu
  if per_cpu ~= nil and per_cpu ~= slurm.NO_VAL64 then return per_cpu, true end
  local per_node = job_desc.min_mem_per_node
  if per_node ~= nil and per_node ~= slurm.NO_VAL64 then return per_node, false end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) == 0 then return slurm.SUCCESS end
  if mem_mb(job_desc) == nil and job_desc.mem_per_tres == nil then
    job_desc.mem_per_tres = "gres/gpu:" .. MB_PER_GPU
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
| `MB_PER_GPU` | `60000` | node memory divided by node GPUs, in MB |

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
| tres_per_job = "gres/gpu:1" | accepted; mem_per_tres = "gres/gpu:60000" |
| tres_per_job = "gres/gpu:1"; min_mem_per_node = 1000 | accepted; mem_per_tres left unset |
| a request with nothing set | accepted; mem_per_tres left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
