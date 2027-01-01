---
layout: script
title: "Limit interactive jobs to one GPU"
seo_title: "Limit interactive jobs to one GPU - Slurm job_submit.lua"
description: "Allow interactive GPU sessions for debugging but cap them at a small GPU count, since an interactive shell keeps its GPUs allocated even while the user is..."
summary: "Allow interactive GPU sessions for debugging but cap them at a small GPU count, since an interactive shell keeps its GPUs allocated even while the user is reading documentation."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-interactive-gpus.lua"
download: /assets/slurm-lua/cap-interactive-gpus.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit interactive jobs to one gpu", "slurm interactive jobs", "cap interactive gpus"]
related:
  - { slug: route-interactive-jobs, title: "Route interactive jobs to an interactive partition" }
  - { slug: block-interactive-in-batch-partitions, title: "Block interactive jobs in batch-only partitions" }
  - { slug: block-batch-in-interactive-partition, title: "Block batch jobs in the interactive partition" }
  - { slug: interactive-qos, title: "Put interactive jobs under an interactive QOS" }
  - { slug: log-interactive-sessions, title: "Log interactive session requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-interactive-gpus.lua](/assets/slurm-lua/cap-interactive-gpus.lua){: .download-link} 68 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-interactive-gpus.lua
  Limit interactive jobs to one GPU

  Allow interactive GPU sessions for debugging but cap them at a small GPU
  count, since an interactive shell keeps its GPUs allocated even while the
  user is reading documentation.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-interactive-gpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_GPUS = 1

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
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
  if not is_batch(job_desc) and gpu_count(job_desc) > MAX_GPUS then
    return reject("Interactive sessions may use at most %d GPU(s).", MAX_GPUS)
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
| `MAX_GPUS` | `1` |  |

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
| tres_per_job = "gres/gpu:4" | rejected (slurm.ERROR) |
| tres_per_job = "gres/gpu:1" | accepted |
| tres_per_job = "gres/gpu:4"; script = "#!/bin/bash\n" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
