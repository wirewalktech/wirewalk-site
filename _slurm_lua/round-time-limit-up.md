---
layout: script
title: "Round time limits up to a fixed step"
seo_title: "Round time limits up to a fixed step - Slurm job_submit.lua"
description: "Round each time limit up to the next multiple of a step such as 15 minutes. Fewer distinct walltimes means fewer distinct backfill reservations for the..."
summary: "Round each time limit up to the next multiple of a step such as 15 minutes. Fewer distinct walltimes means fewer distinct backfill reservations for the scheduler to track."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "round-time-limit-up.lua"
download: /assets/slurm-lua/round-time-limit-up.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua round time limits up to a fixed step", "slurm walltime and time limits", "round time limit up"]
related:
  - { slug: time-limit-vs-partition-max, title: "Reject time limits above the partition MaxTime" }
  - { slug: cap-time-by-partition-table, title: "Apply per-partition time caps from a table" }
  - { slug: set-time-min-for-backfill, title: "Set --time-min so backfill can shrink jobs" }
  - { slug: reject-time-min-above-limit, title: "Reject --time-min larger than --time" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download round-time-limit-up.lua](/assets/slurm-lua/round-time-limit-up.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  round-time-limit-up.lua
  Round time limits up to a fixed step

  Round each time limit up to the next multiple of a step such as 15
  minutes. Fewer distinct walltimes means fewer distinct backfill
  reservations for the scheduler to track.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/round-time-limit-up/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local STEP = 15 -- minutes

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t % STEP == 0 then return slurm.SUCCESS end
  job_desc.time_limit = (math.floor(t / STEP) + 1) * STEP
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
| `STEP` | `15` | minutes |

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
| time_limit = 61 | accepted; time_limit = 75 |
| time_limit = 60 | accepted; time_limit = 60 |
| time_limit = 1 | accepted; time_limit = 15 |
| time_limit = INFINITE | accepted; time_limit = INFINITE |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Rounding up can push a request just over a partition MaxTime. Run a cap after it.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
