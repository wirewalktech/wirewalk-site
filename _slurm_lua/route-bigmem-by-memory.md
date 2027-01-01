---
layout: script
title: "Route large-memory jobs to the bigmem partition"
seo_title: "Route large-memory jobs to the bigmem partition"
description: "Move a job to the large-memory partition when its per-node memory request is more than a standard node has and the user named no partition."
summary: "Move a job to the large-memory partition when its per-node memory request is more than a standard node has and the user named no partition."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-bigmem-by-memory.lua"
download: /assets/slurm-lua/route-bigmem-by-memory.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua route large-memory jobs to the bigmem partition", "slurm partition routing", "route bigmem by memory"]
related:
  - { slug: route-by-node-count, title: "Route jobs to a partition by node count" }
  - { slug: reject-unknown-partition, title: "Reject unknown or inaccessible partition names" }
  - { slug: add-overflow-partition, title: "Add an overflow partition to every request" }
  - { slug: reject-multi-partition, title: "Reject jobs that list several partitions" }
  - { slug: default-mem-by-partition, title: "Set default memory per CPU by partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-bigmem-by-memory.lua](/assets/slurm-lua/route-bigmem-by-memory.lua){: .download-link} 74 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-bigmem-by-memory.lua
  Route large-memory jobs to the bigmem partition

  Move a job to the large-memory partition when its per-node memory request
  is more than a standard node has and the user named no partition.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-bigmem-by-memory/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local STANDARD_NODE_MB = 256000 -- usable memory of a standard node, in MB
local BIGMEM_PARTITION = "bigmem"

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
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
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local mem, per_cpu = mem_mb(job_desc)
  if not mem then return slurm.SUCCESS end
  if per_cpu then mem = mem * cpu_count(job_desc) / node_count(job_desc) end
  if mem > STANDARD_NODE_MB then
    job_desc.partition = BIGMEM_PARTITION
    note("Memory request needs a large-memory node; job sent to partition %s.", BIGMEM_PARTITION)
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
| `STANDARD_NODE_MB` | `256000` | usable memory of a standard node, in MB |
| `BIGMEM_PARTITION` | `"bigmem"` |  |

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
| min_mem_per_node = 500000 | accepted; partition = "bigmem" |
| min_mem_per_node = 100000 | accepted; partition left unset |
| min_mem_per_cpu = 8000; num_tasks = 64 | accepted; partition = "bigmem" |
| min_mem_per_node = 500000; partition = "batch" | accepted; partition = "batch" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
