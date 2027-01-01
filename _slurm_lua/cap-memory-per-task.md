---
layout: script
title: "Cap memory per task"
seo_title: "Cap memory per task - Slurm job_submit.lua"
description: "Limit memory per task (memory per CPU times CPUs per task). Useful on clusters that sell fixed-size task slots, where one fat task would take several..."
summary: "Limit memory per task (memory per CPU times CPUs per task). Useful on clusters that sell fixed-size task slots, where one fat task would take several slots' worth of memory."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-memory-per-task.lua"
download: /assets/slurm-lua/cap-memory-per-task.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap memory per task", "slurm memory requests", "cap memory per task"]
related:
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
  - { slug: cap-mem-per-cpu, title: "Cap memory per CPU on Slurm jobs" }
  - { slug: cap-mem-per-node, title: "Cap memory per node on Slurm jobs" }
  - { slug: default-mem-per-cpu, title: "Set a default memory per CPU" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-memory-per-task.lua](/assets/slurm-lua/cap-memory-per-task.lua){: .download-link} 57 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-memory-per-task.lua
  Cap memory per task

  Limit memory per task (memory per CPU times CPUs per task). Useful on
  clusters that sell fixed-size task slots, where one fat task would take
  several slots' worth of memory.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-memory-per-task/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MB_PER_TASK = 64000 -- MB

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
  local mem, per_cpu = mem_mb(job_desc)
  if not (mem and per_cpu) then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if mem * cpt > MAX_MB_PER_TASK then
    return reject("%d MB per task is above the %d MB limit.", mem * cpt, MAX_MB_PER_TASK)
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
| `MAX_MB_PER_TASK` | `64000` | MB |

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
| min_mem_per_cpu = 8000; cpus_per_task = 16 | rejected (slurm.ERROR) |
| min_mem_per_cpu = 8000; cpus_per_task = 8 | accepted |
| min_mem_per_cpu = 70000 | rejected (slurm.ERROR) |
| min_mem_per_node = 999999 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
