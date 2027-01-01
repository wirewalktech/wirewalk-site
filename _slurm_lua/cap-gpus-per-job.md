---
layout: script
title: "Cap total GPUs per Slurm job"
seo_title: "Cap total GPUs per Slurm job (job_submit.lua)"
description: "Limit the GPUs one job can hold, counting per-node requests across nodes and per-task requests across tasks, so no single submission takes the whole GPU pool."
summary: "Limit the GPUs one job can hold, counting per-node requests across nodes and per-task requests across tasks, so no single submission takes the whole GPU pool."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-gpus-per-job.lua"
download: /assets/slurm-lua/cap-gpus-per-job.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap total gpus per slurm job", "slurm gpu requests", "cap gpus per job"]
related:
  - { slug: default-cpus-per-gpu, title: "Set default CPUs per GPU" }
  - { slug: cap-cpus-per-gpu, title: "Cap CPUs per GPU on GPU jobs" }
  - { slug: default-mem-per-gpu, title: "Set default memory per GPU" }
  - { slug: cap-mem-per-gpu, title: "Cap memory per GPU" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-gpus-per-job.lua](/assets/slurm-lua/cap-gpus-per-job.lua){: .download-link} 72 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-gpus-per-job.lua
  Cap total GPUs per Slurm job

  Limit the GPUs one job can hold, counting per-node requests across nodes
  and per-task requests across tasks, so no single submission takes the
  whole GPU pool.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpus-per-job/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPUS = 16 -- per job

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

-- Tasks requested, defaulting to 1 when --ntasks was not given.
local function task_count(job_desc)
  local n = job_desc.num_tasks
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  local total = math.max(gpus_in(job_desc.tres_per_job),
                         gpus_in(job_desc.tres_per_node) * node_count(job_desc),
                         gpus_in(job_desc.tres_per_task) * task_count(job_desc))
  if total > MAX_GPUS then
    return reject("This job asks for %d GPUs; the per-job limit is %d.", total, MAX_GPUS)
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
| `MAX_GPUS` | `16` | per job |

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
| tres_per_job = "gres/gpu:32" | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:4"; min_nodes = 8 | rejected (slurm.ERROR) |
| tres_per_task = "gres/gpu:1"; num_tasks = 64 | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:4"; min_nodes = 4 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
