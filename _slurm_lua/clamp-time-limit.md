---
layout: script
title: "Lower oversized time limits instead of rejecting"
seo_title: "Lower oversized time limits instead of rejecting"
description: "Quietly reduce a time limit that is above the site maximum and tell the user what happened."
summary: "Quietly reduce a time limit that is above the site maximum and tell the user what happened. Friendlier than a rejection for workflows that hard-code a large --time."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "clamp-time-limit.lua"
download: /assets/slurm-lua/clamp-time-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua lower oversized time limits instead of rejecting", "slurm walltime and time limits", "clamp time limit"]
related:
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
  - { slug: reject-unlimited-time, title: "Reject jobs that ask for unlimited time" }
  - { slug: round-time-limit-up, title: "Round time limits up to a fixed step" }
  - { slug: time-limit-vs-partition-max, title: "Reject time limits above the partition MaxTime" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download clamp-time-limit.lua](/assets/slurm-lua/clamp-time-limit.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  clamp-time-limit.lua
  Lower oversized time limits instead of rejecting

  Quietly reduce a time limit that is above the site maximum and tell the
  user what happened. Friendlier than a rejection for workflows that
  hard-code a large --time.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/clamp-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MINUTES = 2 * 1440 -- time limits above this are lowered to it

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_MINUTES) then
    job_desc.time_limit = MAX_MINUTES
    note("Time limit reduced to the site maximum of %s.", fmt_time(MAX_MINUTES))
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
| `MAX_MINUTES` | `2 * 1440` | time limits above this are lowered to it |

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
| time_limit = 5000 | accepted; time_limit = 2880 |
| time_limit = INFINITE | accepted; time_limit = 2880 |
| time_limit = 100 | accepted; time_limit = 100 |
| a request with nothing set | accepted; time_limit left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
