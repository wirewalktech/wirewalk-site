---
layout: script
title: "Set default memory per CPU by partition"
seo_title: "Set default memory per CPU by partition - Slurm job_submit.lua"
description: "Apply a different default memory per CPU depending on the partition, for clusters where node types differ a lot in memory per core."
summary: "Apply a different default memory per CPU depending on the partition, for clusters where node types differ a lot in memory per core."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-mem-by-partition.lua"
download: /assets/slurm-lua/default-mem-by-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set default memory per cpu by partition", "slurm memory requests", "default mem by partition"]
related:
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
  - { slug: reject-mem-zero, title: "Reject --mem=0 on shared partitions" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
  - { slug: route-bigmem-by-memory, title: "Route large-memory jobs to the bigmem partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-mem-by-partition.lua](/assets/slurm-lua/default-mem-by-partition.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-mem-by-partition.lua
  Set default memory per CPU by partition

  Apply a different default memory per CPU depending on the partition, for
  clusters where node types differ a lot in memory per core.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-mem-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULTS = { batch = 3800, bigmem = 15000, gpu = 7500 } -- MB per CPU, by partition
local FALLBACK_MB = 2000 -- MB per CPU elsewhere

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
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
  if mem_mb(job_desc) ~= nil or job_desc.mem_per_tres ~= nil then return slurm.SUCCESS end
  local part = job_desc.partition or default_partition(part_list)
  job_desc.min_mem_per_cpu = DEFAULTS[part] or FALLBACK_MB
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
| `DEFAULTS` | `{ batch = 3800, bigmem = 15000, gpu = 7500 }` | MB per CPU, by partition |
| `FALLBACK_MB` | `2000` | MB per CPU elsewhere |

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
| a request with nothing set | accepted; min_mem_per_cpu = 3800 |
| partition = "bigmem" | accepted; min_mem_per_cpu = 15000 |
| partition = "debug" | accepted; min_mem_per_cpu = 2000 |
| partition = "gpu"; min_mem_per_node = 5 | accepted; min_mem_per_node = 5 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
