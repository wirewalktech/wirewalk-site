---
layout: script
title: "Warn when a job targets a partition that is down"
seo_title: "Warn when a job targets a partition that is down"
description: "Tell the user at submit time that the partition they chose is not currently starting jobs, so they are not left wondering why nothing runs."
summary: "Tell the user at submit time that the partition they chose is not currently starting jobs, so they are not left wondering why nothing runs."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-partition-down.lua"
download: /assets/slurm-lua/warn-partition-down.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when a job targets a partition that is down", "slurm partition routing", "warn partition down"]
related:
  - { slug: route-serial-jobs, title: "Route single-core jobs to a serial partition" }
  - { slug: route-array-jobs, title: "Route job arrays to a high-throughput partition" }
  - { slug: debug-partition-guard, title: "Keep the debug partition for small test jobs" }
  - { slug: route-exclusive-jobs, title: "Route --exclusive jobs to the whole-node partition" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-partition-down.lua](/assets/slurm-lua/warn-partition-down.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-partition-down.lua
  Warn when a job targets a partition that is down

  Tell the user at submit time that the partition they chose is not
  currently starting jobs, so they are not left wondering why nothing runs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-partition-down/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local UP = 3 -- PARTITION_UP in slurm.h (SUBMIT and SCHED bits set)

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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

local function check(job_desc, part_list, uid, job_rec)
  for _, name in ipairs(partitions_of(job_desc)) do
    local part = part_list[name]
    if part ~= nil and part.state_up ~= UP then
      note("Partition %s is not starting jobs right now. Your job is queued and will wait until it reopens.", name)
    end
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
| `UP` | `3` | PARTITION_UP in slurm.h (SUBMIT and SCHED bits set) |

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
| partition = "gpu"; partitions: gpu (state_up=1) | accepted; message contains "not starting jobs" |
| partition = "gpu"; partitions: gpu (state_up=3) | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
