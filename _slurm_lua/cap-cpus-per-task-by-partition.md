---
layout: script
title: "Cap CPUs per task by partition"
seo_title: "Cap CPUs per task by partition - Slurm job_submit.lua"
description: "Apply a per-partition ceiling on --cpus-per-task from a table, for clusters whose partitions have different core counts per node."
summary: "Apply a per-partition ceiling on --cpus-per-task from a table, for clusters whose partitions have different core counts per node."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-cpus-per-task-by-partition.lua"
download: /assets/slurm-lua/cap-cpus-per-task-by-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap cpus per task by partition", "slurm cpu, task and node counts", "cap cpus per task by partition"]
related:
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
  - { slug: cap-total-cpus, title: "Cap total CPUs per Slurm job" }
  - { slug: cap-node-count, title: "Cap the number of nodes per Slurm job" }
  - { slug: default-no-hyperthreads, title: "Default jobs to one thread per core" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-cpus-per-task-by-partition.lua](/assets/slurm-lua/cap-cpus-per-task-by-partition.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-cpus-per-task-by-partition.lua
  Cap CPUs per task by partition

  Apply a per-partition ceiling on --cpus-per-task from a table, for
  clusters whose partitions have different core counts per node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-cpus-per-task-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CORES = { batch = 64, gpu = 32, bigmem = 96 } -- cores per node, by partition

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local cap = name and CORES[name]
  if cap and cpt > cap then
    return reject("Nodes in partition %s have %d cores; --cpus-per-task=%d cannot fit.", name, cap, cpt)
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
| `CORES` | `{ batch = 64, gpu = 32, bigmem = 96 }` | cores per node, by partition |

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
| partition = "gpu"; cpus_per_task = 48 | rejected (slurm.ERROR) |
| partition = "bigmem"; cpus_per_task = 96 | accepted |
| cpus_per_task = 65 | rejected (slurm.ERROR) |
| partition = "debug"; cpus_per_task = 500 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
