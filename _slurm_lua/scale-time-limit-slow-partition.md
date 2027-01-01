---
layout: script
title: "Scale time limits on slower hardware partitions"
seo_title: "Scale time limits on slower hardware partitions"
description: "Multiply the requested time limit by a factor when the job goes to a partition of older, slower nodes, so a script tuned for the fast partition does not..."
summary: "Multiply the requested time limit by a factor when the job goes to a partition of older, slower nodes, so a script tuned for the fast partition does not time out there."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "scale-time-limit-slow-partition.lua"
download: /assets/slurm-lua/scale-time-limit-slow-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua scale time limits on slower hardware partitions", "slurm walltime and time limits", "scale time limit slow partition"]
related:
  - { slug: default-time-limit-by-qos, title: "Set a default time limit from the QOS" }
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
  - { slug: cap-gpu-hours, title: "Cap GPU-hours per Slurm job" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download scale-time-limit-slow-partition.lua](/assets/slurm-lua/scale-time-limit-slow-partition.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  scale-time-limit-slow-partition.lua
  Scale time limits on slower hardware partitions

  Multiply the requested time limit by a factor when the job goes to a
  partition of older, slower nodes, so a script tuned for the fast partition
  does not time out there.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/scale-time-limit-slow-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FACTOR = { long = 1.5 } -- by partition name; 1.5 means 50% more time

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE then return slurm.SUCCESS end
  local factor = FACTOR[job_desc.partition or ""]
  if factor then
    job_desc.time_limit = math.ceil(t * factor)
    note("Time limit scaled by %.2f for partition %s.", factor, job_desc.partition)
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
| `FACTOR` | `{ long = 1.5 }` | by partition name; 1.5 means 50% more time |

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
| partition = "long"; time_limit = 100 | accepted; time_limit = 150 |
| partition = "batch"; time_limit = 100 | accepted; time_limit = 100 |
| time_limit = 7 | accepted; time_limit = 7 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Run it before any cap script, or the scaled value can exceed the partition MaxTime.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
