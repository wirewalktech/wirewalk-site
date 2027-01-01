---
layout: script
title: "Raise very short time limits to a floor"
seo_title: "Raise very short time limits to a floor - Slurm job_submit.lua"
description: "Bump time limits below a floor up to the floor. One-minute limits are usually a mistake and the job dies in the prolog or module load before it does anything."
summary: "Bump time limits below a floor up to the floor. One-minute limits are usually a mistake and the job dies in the prolog or module load before it does anything."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "min-time-limit-floor.lua"
download: /assets/slurm-lua/min-time-limit-floor.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua raise very short time limits to a floor", "slurm walltime and time limits", "min time limit floor"]
related:
  - { slug: cap-gpu-hours, title: "Cap GPU-hours per Slurm job" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
  - { slug: cap-time-limit, title: "Cap Slurm job time limits cluster-wide" }
  - { slug: clamp-time-limit, title: "Lower oversized time limits instead of rejecting" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download min-time-limit-floor.lua](/assets/slurm-lua/min-time-limit-floor.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  min-time-limit-floor.lua
  Raise very short time limits to a floor

  Bump time limits below a floor up to the floor. One-minute limits are
  usually a mistake and the job dies in the prolog or module load before it
  does anything.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/min-time-limit-floor/
  Wirewalk Advisory. Provided as is, without warranty.
]]


-- Settings. Edit these for your site.
local FLOOR = 5 -- minutes

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and t < FLOOR then
    job_desc.time_limit = FLOOR
    note("Time limit raised to the %d minute minimum.", FLOOR)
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
| `FLOOR` | `5` | minutes |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| time_limit = 1 | accepted; time_limit = 5 |
| time_limit = 5 | accepted; time_limit = 5 |
| a request with nothing set | accepted |

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
