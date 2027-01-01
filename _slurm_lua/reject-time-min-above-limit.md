---
layout: script
title: "Reject --time-min larger than --time"
seo_title: "Reject --time-min larger than --time - Slurm job_submit.lua"
description: "Catch a minimum time that is greater than the time limit. It is almost always a typo and the scheduler's own error for it is hard for users to read."
summary: "Catch a minimum time that is greater than the time limit. It is almost always a typo and the scheduler's own error for it is hard for users to read."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-time-min-above-limit.lua"
download: /assets/slurm-lua/reject-time-min-above-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject --time-min larger than --time", "slurm walltime and time limits", "reject time min above limit"]
related:
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
  - { slug: reject-fewer-tasks-than-nodes, title: "Reject jobs with fewer tasks than nodes" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-time-min-above-limit.lua](/assets/slurm-lua/reject-time-min-above-limit.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-time-min-above-limit.lua
  Reject --time-min larger than --time

  Catch a minimum time that is greater than the time limit. It is almost
  always a typo and the scheduler's own error for it is hard for users to
  read.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-time-min-above-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local t, m = job_desc.time_limit, job_desc.time_min
  if t ~= slurm.NO_VAL and m ~= slurm.NO_VAL and t ~= slurm.INFINITE and m > t then
    return reject("--time-min (%d min) is larger than --time (%d min).", m, t)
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
| time_limit = 60; time_min = 120 | rejected (slurm.ERROR) |
| time_limit = 60; time_min = 60 | accepted |
| time_min = 10 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
