---
layout: script
title: "Pick the first partition whose MaxTime fits the job"
seo_title: "Pick the first partition whose MaxTime fits the job"
description: "Walk an ordered list of partitions and choose the first one whose MaxTime covers the requested time limit, using the live partition settings instead of a..."
summary: "Walk an ordered list of partitions and choose the first one whose MaxTime covers the requested time limit, using the live partition settings instead of a copy in the script."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "pick-partition-by-walltime-fit.lua"
download: /assets/slurm-lua/pick-partition-by-walltime-fit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua pick the first partition whose maxtime fits the job", "slurm partition routing", "pick partition by walltime fit"]
related:
  - { slug: require-explicit-partition, title: "Require every job to name a partition" }
  - { slug: add-scavenger-partition, title: "Add a preemptible partition to requeueable jobs" }
  - { slug: normalize-partition-case, title: "Lowercase partition names in submissions" }
  - { slug: route-by-qos, title: "Choose the partition from the requested QOS" }
  - { slug: time-limit-vs-partition-max, title: "Reject time limits above the partition MaxTime" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download pick-partition-by-walltime-fit.lua](/assets/slurm-lua/pick-partition-by-walltime-fit.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  pick-partition-by-walltime-fit.lua
  Pick the first partition whose MaxTime fits the job

  Walk an ordered list of partitions and choose the first one whose MaxTime
  covers the requested time limit, using the live partition settings instead
  of a copy in the script.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/pick-partition-by-walltime-fit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ORDER = { "debug", "batch", "long" } -- shortest MaxTime first

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if job_desc.partition ~= nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(ORDER) do
    local part = part_list[name]
    if part ~= nil and (part.max_time == slurm.INFINITE or (t ~= slurm.INFINITE and t <= part.max_time)) then
      job_desc.partition = name
      return slurm.SUCCESS
    end
  end
  return reject("No partition accepts a time limit that long.")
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
| `ORDER` | `{ "debug", "batch", "long" }` | shortest MaxTime first |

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
| time_limit = 10 | accepted; partition = "debug" |
| time_limit = 1000 | accepted; partition = "batch" |
| time_limit = 20000 | accepted; partition = "long" |
| time_limit = 30000 | rejected (slurm.ERROR) |
| a request with nothing set | accepted; partition left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
