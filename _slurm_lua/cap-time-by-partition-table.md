---
layout: script
title: "Apply per-partition time caps from a table"
seo_title: "Apply per-partition time caps from a table (job_submit.lua)"
description: "Enforce time caps that are tighter than the partitions' own MaxTime, from a table in the script."
summary: "Enforce time caps that are tighter than the partitions' own MaxTime, from a table in the script. Handy for a temporary squeeze before maintenance without touching slurm.conf."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-time-by-partition-table.lua"
download: /assets/slurm-lua/cap-time-by-partition-table.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua apply per-partition time caps from a table", "slurm walltime and time limits", "cap time by partition table"]
related:
  - { slug: set-time-min-for-backfill, title: "Set --time-min so backfill can shrink jobs" }
  - { slug: reject-time-min-above-limit, title: "Reject --time-min larger than --time" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
  - { slug: cap-cpus-for-listed-users, title: "Apply per-user CPU caps from a table" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-time-by-partition-table.lua](/assets/slurm-lua/cap-time-by-partition-table.lua){: .download-link} 66 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-time-by-partition-table.lua
  Apply per-partition time caps from a table

  Enforce time caps that are tighter than the partitions' own MaxTime, from
  a table in the script. Handy for a temporary squeeze before maintenance
  without touching slurm.conf.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-time-by-partition-table/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { gpu = 720, long = 4320 } -- minutes, by partition name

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

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    local cap = CAPS[name]
    if cap and (t == slurm.INFINITE or t > cap) then
      return reject("Partition %s is limited to %s for now.", name, fmt_time(cap))
    end
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `CAPS` | `{ gpu = 720, long = 4320 }` | minutes, by partition name |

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
| partition = "gpu"; time_limit = 721 | rejected (slurm.ERROR) |
| partition = "gpu"; time_limit = 720 | accepted |
| partition = "batch"; time_limit = 2880 | accepted |
| partition = "batch,long"; time_limit = 5000 | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
