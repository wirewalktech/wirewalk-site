---
layout: script
title: "Reject time limits above the partition MaxTime"
seo_title: "Reject time limits above the partition MaxTime"
description: "Compare the request with the MaxTime of the partition it names and reject it straight away with a clear message."
summary: "Compare the request with the MaxTime of the partition it names and reject it straight away with a clear message. Without this the job is accepted and sits pending forever with reason PartitionTimeLimit."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "time-limit-vs-partition-max.lua"
download: /assets/slurm-lua/time-limit-vs-partition-max.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject time limits above the partition maxtime", "slurm walltime and time limits", "time limit vs partition max"]
related:
  - { slug: cap-time-by-partition-table, title: "Apply per-partition time caps from a table" }
  - { slug: set-time-min-for-backfill, title: "Set --time-min so backfill can shrink jobs" }
  - { slug: reject-time-min-above-limit, title: "Reject --time-min larger than --time" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
  - { slug: reject-mem-over-partition-max, title: "Reject memory above the partition MaxMemPerNode" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download time-limit-vs-partition-max.lua](/assets/slurm-lua/time-limit-vs-partition-max.lua){: .download-link} 70 lines, Lua 5.1 to 5.4.

```lua
--[[
  time-limit-vs-partition-max.lua
  Reject time limits above the partition MaxTime

  Compare the request with the MaxTime of the partition it names and reject
  it straight away with a clear message. Without this the job is accepted
  and sits pending forever with reason PartitionTimeLimit.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/time-limit-vs-partition-max/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local names = partitions_of(job_desc)
  if #names == 0 then names = { default_partition(part_list) } end
  local fits = false
  for _, name in ipairs(names) do
    local part = part_list[name]
    if part == nil or part.max_time == nil or part.max_time == slurm.INFINITE or
       (t ~= slurm.INFINITE and t <= part.max_time) then
      fits = true
    end
  end
  if not fits then
    return reject("Time limit is longer than partition %s allows.", table.concat(names, ","))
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
| time_limit = 3000 | rejected (slurm.ERROR) |
| time_limit = 2880 | accepted |
| partition = "debug"; time_limit = 31 | rejected (slurm.ERROR) |
| partition = "debug,long"; time_limit = 5000 | accepted |
| partition = "debug"; time_limit = INFINITE | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A partition the user cannot see is not in part_list and is treated as fitting.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
