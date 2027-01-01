---
layout: script
title: "Set --time-min so backfill can shrink jobs"
seo_title: "Set --time-min so backfill can shrink jobs (job_submit.lua)"
description: "Give every job a minimum time equal to a fraction of its time limit when the user set none."
summary: "Give every job a minimum time equal to a fraction of its time limit when the user set none. The backfill scheduler may then start the job early with a shorter limit to fill a gap."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "set-time-min-for-backfill.lua"
download: /assets/slurm-lua/set-time-min-for-backfill.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set --time-min so backfill can shrink jobs", "slurm walltime and time limits", "set time min for backfill"]
related:
  - { slug: reject-time-min-above-limit, title: "Reject --time-min larger than --time" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download set-time-min-for-backfill.lua](/assets/slurm-lua/set-time-min-for-backfill.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  set-time-min-for-backfill.lua
  Set --time-min so backfill can shrink jobs

  Give every job a minimum time equal to a fraction of its time limit when
  the user set none. The backfill scheduler may then start the job early
  with a shorter limit to fill a gap.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/set-time-min-for-backfill/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FRACTION = 0.5 -- time_min as a share of the time limit
local SMALLEST = 30 -- minutes; jobs shorter than this are left alone

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t < SMALLEST then return slurm.SUCCESS end
  if job_desc.time_min ~= slurm.NO_VAL then return slurm.SUCCESS end
  job_desc.time_min = math.max(SMALLEST, math.floor(t * FRACTION))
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
| `FRACTION` | `0.5` | time_min as a share of the time limit |
| `SMALLEST` | `30` | minutes; jobs shorter than this are left alone |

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
| time_limit = 600 | accepted; time_min = 300 |
| time_limit = 40 | accepted; time_min = 30 |
| time_limit = 20 | accepted; time_min left unset |
| time_limit = 600; time_min = 100 | accepted; time_min = 100 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Only do this if your applications checkpoint. A job started with a shortened limit is killed at that limit.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
