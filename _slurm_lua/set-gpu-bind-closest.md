---
layout: script
title: "Bind tasks to their nearest GPU by default"
seo_title: "Bind tasks to their nearest GPU by default (job_submit.lua)"
description: "Set --gpu-bind=closest for multi-task GPU jobs that did not choose a binding, so each task uses the GPU attached to its own socket."
summary: "Set --gpu-bind=closest for multi-task GPU jobs that did not choose a binding, so each task uses the GPU attached to its own socket."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "set-gpu-bind-closest.lua"
download: /assets/slurm-lua/set-gpu-bind-closest.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua bind tasks to their nearest gpu by default", "slurm gpu requests", "set gpu bind closest"]
related:
  - { slug: allow-short-cpu-jobs-on-gpu-nodes, title: "Let only short CPU jobs onto GPU partitions" }
  - { slug: reject-gpu-count-zero, title: "Reject GPU requests with a count of zero" }
  - { slug: require-gpu-in-gpu-partition, title: "Require a GPU request in GPU partitions" }
  - { slug: block-gpu-outside-gpu-partition, title: "Reject GPU requests outside GPU partitions" }
  - { slug: reject-fewer-tasks-than-nodes, title: "Reject jobs with fewer tasks than nodes" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download set-gpu-bind-closest.lua](/assets/slurm-lua/set-gpu-bind-closest.lua){: .download-link} 60 lines, Lua 5.1 to 5.4.

```lua
--[[
  set-gpu-bind-closest.lua
  Bind tasks to their nearest GPU by default

  Set --gpu-bind=closest for multi-task GPU jobs that did not choose a
  binding, so each task uses the GPU attached to its own socket.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/set-gpu-bind-closest/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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

-- Tasks requested, defaulting to 1 when --ntasks was not given.
local function task_count(job_desc)
  local n = job_desc.num_tasks
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) > 0 and job_desc.tres_bind == nil and task_count(job_desc) > 1 then
    job_desc.tres_bind = "gres/gpu:closest"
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
| tres_per_node = "gres/gpu:4"; num_tasks = 4 | accepted; tres_bind = "gres/gpu:closest" |
| tres_per_node = "gres/gpu:4"; num_tasks = 4; tres_bind = "gres/gpu:single:1" | accepted; tres_bind = "gres/gpu:single:1" |
| tres_per_node = "gres/gpu:1" | accepted; tres_bind left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
