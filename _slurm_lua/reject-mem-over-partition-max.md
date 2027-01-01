---
layout: script
title: "Reject memory above the partition MaxMemPerNode"
seo_title: "Reject memory above the partition MaxMemPerNode"
description: "Check --mem against the MaxMemPerNode of the requested partition and say which partition and which limit were hit, instead of leaving the job pending."
summary: "Check --mem against the MaxMemPerNode of the requested partition and say which partition and which limit were hit, instead of leaving the job pending."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-mem-over-partition-max.lua"
download: /assets/slurm-lua/reject-mem-over-partition-max.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject memory above the partition maxmempernode", "slurm memory requests", "reject mem over partition max"]
related:
  - { slug: require-mem-on-shared-partitions, title: "Require --mem only on shared partitions" }
  - { slug: round-memory-to-gb, title: "Round memory requests up to whole gigabytes" }
  - { slug: cap-tmp-disk-request, title: "Cap --tmp local disk requests" }
  - { slug: default-tmp-disk, title: "Set a default --tmp local disk request" }
  - { slug: time-limit-vs-partition-max, title: "Reject time limits above the partition MaxTime" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-mem-over-partition-max.lua](/assets/slurm-lua/reject-mem-over-partition-max.lua){: .download-link} 64 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-mem-over-partition-max.lua
  Reject memory above the partition MaxMemPerNode

  Check --mem against the MaxMemPerNode of the requested partition and say
  which partition and which limit were hit, instead of leaving the job
  pending.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-mem-over-partition-max/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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
  if not mem or per_cpu then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local part = name and part_list[name]
  if part == nil then return slurm.SUCCESS end
  local cap = part.max_mem_per_node
  if cap ~= nil and cap ~= slurm.NO_VAL64 and cap > 0 and mem > cap then
    return reject("Partition %s allows at most %d MB per node; you asked for %d MB.", name, cap, mem)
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
| min_mem_per_node = 300000 | rejected (slurm.ERROR) |
| min_mem_per_node = 256000 | accepted |
| partition = "bigmem"; min_mem_per_node = 300000 | accepted |
| partition = "debug"; min_mem_per_node = 9999999 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Only single-partition requests are checked. Partitions without MaxMemPerNode are not limited.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
