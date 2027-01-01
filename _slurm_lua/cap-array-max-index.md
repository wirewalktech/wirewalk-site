---
layout: script
title: "Reject array indexes above MaxArraySize"
seo_title: "Reject array indexes above MaxArraySize - Slurm job_submit.lua"
description: "Check the highest array index against MaxArraySize and explain the limit. Users are often surprised that --array=100000-100010 fails even though it has..."
summary: "Check the highest array index against MaxArraySize and explain the limit. Users are often surprised that --array=100000-100010 fails even though it has only eleven tasks."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-array-max-index.lua"
download: /assets/slurm-lua/cap-array-max-index.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject array indexes above maxarraysize", "slurm job arrays and dependencies", "cap array max index"]
related:
  - { slug: cap-array-task-time, title: "Cap the time limit of array tasks" }
  - { slug: cap-array-total-cpus, title: "Cap total CPUs across a job array" }
  - { slug: validate-dependency-syntax, title: "Validate --dependency strings at submit time" }
  - { slug: cap-dependency-count, title: "Limit how many jobs one job may depend on" }
  - { slug: time-limit-vs-partition-max, title: "Reject time limits above the partition MaxTime" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-array-max-index.lua](/assets/slurm-lua/cap-array-max-index.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-array-max-index.lua
  Reject array indexes above MaxArraySize

  Check the highest array index against MaxArraySize and explain the limit.
  Users are often surprised that --array=100000-100010 fails even though it
  has only eleven tasks.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-array-max-index/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_ARRAY_SIZE = 1001 -- MaxArraySize from slurm.conf

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local spec = job_desc.array_inx
  if spec == nil then return slurm.SUCCESS end
  local top = 0
  for n in spec:gsub("%%%d+$", ""):gmatch("%d+") do
    if tonumber(n) > top then top = tonumber(n) end
  end
  if top >= MAX_ARRAY_SIZE then
    return reject("Array index %d is too high. Indexes must be below %d no matter how many tasks there are.", top, MAX_ARRAY_SIZE)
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
| `MAX_ARRAY_SIZE` | `1001` | MaxArraySize from slurm.conf |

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
| array_inx = "100000-100010" | rejected (slurm.ERROR) |
| array_inx = "0-1000" | accepted |
| array_inx = "0-1001%5" | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A step value counts as an index in this simple scan, so --array=0-10:5000 is rejected too.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
