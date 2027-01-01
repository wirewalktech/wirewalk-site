---
layout: script
title: "Limit how many partitions a job may list"
seo_title: "Limit how many partitions a job may list (job_submit.lua)"
description: "Allow multi-partition submissions but cap the number of partitions. Each extra partition multiplies the scheduler's work for that job on every pass."
summary: "Allow multi-partition submissions but cap the number of partitions. Each extra partition multiplies the scheduler's work for that job on every pass."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-partition-list-length.lua"
download: /assets/slurm-lua/cap-partition-list-length.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit how many partitions a job may list", "slurm partition routing", "cap partition list length"]
related:
  - { slug: alias-retired-partitions, title: "Rewrite retired partition names to new ones" }
  - { slug: default-partition-by-account, title: "Choose the default partition from the account" }
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
  - { slug: warn-partition-down, title: "Warn when a job targets a partition that is down" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-partition-list-length.lua](/assets/slurm-lua/cap-partition-list-length.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-partition-list-length.lua
  Limit how many partitions a job may list

  Allow multi-partition submissions but cap the number of partitions. Each
  extra partition multiplies the scheduler's work for that job on every
  pass.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-partition-list-length/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_PARTITIONS = 3 -- per job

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

local function check(job_desc, part_list, uid, job_rec)
  local names = partitions_of(job_desc)
  if #names > MAX_PARTITIONS then
    return reject("%d partitions listed; at most %d are allowed.", #names, MAX_PARTITIONS)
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
| `MAX_PARTITIONS` | `3` | per job |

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
| partition = "a,b,c,d" | rejected (slurm.ERROR) |
| partition = "a,b,c" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
