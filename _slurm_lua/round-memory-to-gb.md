---
layout: script
title: "Round memory requests up to whole gigabytes"
seo_title: "Round memory requests up to whole gigabytes (job_submit.lua)"
description: "Round per-node memory requests up to the next gigabyte. Odd megabyte values fragment node memory and leave slivers no other job can use."
summary: "Round per-node memory requests up to the next gigabyte. Odd megabyte values fragment node memory and leave slivers no other job can use."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "round-memory-to-gb.lua"
download: /assets/slurm-lua/round-memory-to-gb.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua round memory requests up to whole gigabytes", "slurm memory requests", "round memory to gb"]
related:
  - { slug: cap-tmp-disk-request, title: "Cap --tmp local disk requests" }
  - { slug: default-tmp-disk, title: "Set a default --tmp local disk request" }
  - { slug: reject-mem-per-cpu-on-gpu-partition, title: "Require --mem-per-gpu or --mem on GPU partitions" }
  - { slug: cap-memory-per-task, title: "Cap memory per task" }
  - { slug: round-cpus-to-whole-cores, title: "Round CPUs per task up to whole cores" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download round-memory-to-gb.lua](/assets/slurm-lua/round-memory-to-gb.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  round-memory-to-gb.lua
  Round memory requests up to whole gigabytes

  Round per-node memory requests up to the next gigabyte. Odd megabyte
  values fragment node memory and leave slivers no other job can use.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/round-memory-to-gb/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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
  if mem and not per_cpu and mem > 0 and mem % 1024 ~= 0 then
    job_desc.min_mem_per_node = (math.floor(mem / 1024) + 1) * 1024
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
| min_mem_per_node = 1500 | accepted; min_mem_per_node = 2048 |
| min_mem_per_node = 4096 | accepted; min_mem_per_node = 4096 |
| min_mem_per_cpu = 1500 | accepted; min_mem_per_cpu = 1500 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
