---
layout: script
title: "Require a memory request on every Slurm job"
seo_title: "Require a memory request on every Slurm job (job_submit.lua)"
description: "Reject jobs that give neither --mem nor --mem-per-cpu (nor --mem-per-gpu). Jobs that inherit DefMemPerCPU either get killed for using more or block memory..."
summary: "Reject jobs that give neither --mem nor --mem-per-cpu (nor --mem-per-gpu). Jobs that inherit DefMemPerCPU either get killed for using more or block memory they never touch."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-memory-request.lua"
download: /assets/slurm-lua/require-memory-request.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a memory request on every slurm job", "slurm memory requests", "require memory request"]
related:
  - { slug: cap-mem-per-cpu, title: "Cap memory per CPU on Slurm jobs" }
  - { slug: cap-mem-per-node, title: "Cap memory per node on Slurm jobs" }
  - { slug: default-mem-per-cpu, title: "Set a default memory per CPU" }
  - { slug: default-mem-by-partition, title: "Set default memory per CPU by partition" }
  - { slug: require-gpu-in-gpu-partition, title: "Require a GPU request in GPU partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-memory-request.lua](/assets/slurm-lua/require-memory-request.lua){: .download-link} 50 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-memory-request.lua
  Require a memory request on every Slurm job

  Reject jobs that give neither --mem nor --mem-per-cpu (nor --mem-per-gpu).
  Jobs that inherit DefMemPerCPU either get killed for using more or block
  memory they never touch.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-memory-request/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  if mem_mb(job_desc) == nil and job_desc.mem_per_tres == nil then
    return reject("No memory request. Add --mem=<size> or --mem-per-cpu=<size>.")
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
| a request with nothing set | rejected (slurm.ERROR) |
| min_mem_per_cpu = 2000 | accepted |
| min_mem_per_node = 16000 | accepted |
| mem_per_tres = "gres/gpu:8000" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
