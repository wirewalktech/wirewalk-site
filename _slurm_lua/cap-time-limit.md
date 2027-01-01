---
layout: script
title: "Cap Slurm job time limits cluster-wide"
seo_title: "Cap Slurm job time limits cluster-wide (job_submit.lua)"
description: "Reject any job asking for more walltime than a single cluster-wide maximum, on submit and on scontrol update."
summary: "Reject any job asking for more walltime than a single cluster-wide maximum, on submit and on scontrol update. Use it when partitions have different MaxTime values but policy has one hard ceiling."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-time-limit.lua"
download: /assets/slurm-lua/cap-time-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap slurm job time limits cluster-wide", "slurm walltime and time limits", "cap time limit"]
related:
  - { slug: clamp-time-limit, title: "Lower oversized time limits instead of rejecting" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
  - { slug: reject-unlimited-time, title: "Reject jobs that ask for unlimited time" }
  - { slug: round-time-limit-up, title: "Round time limits up to a fixed step" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-time-limit.lua](/assets/slurm-lua/cap-time-limit.lua){: .download-link} 53 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-time-limit.lua
  Cap Slurm job time limits cluster-wide

  Reject any job asking for more walltime than a single cluster-wide
  maximum, on submit and on scontrol update. Use it when partitions have
  different MaxTime values but policy has one hard ceiling.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MINUTES = 7 * 1440 -- longest allowed time limit, in minutes

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  if t == slurm.INFINITE or t > MAX_MINUTES then
    return reject("Time limit is above the site maximum of %s.", fmt_time(MAX_MINUTES))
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
| `MAX_MINUTES` | `7 * 1440` | longest allowed time limit, in minutes |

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
| time_limit = 10081 | rejected (slurm.ERROR) |
| time_limit = 10080 | accepted |
| time_limit = INFINITE | rejected (slurm.ERROR) |
| a request with nothing set | accepted |
| time_limit = 20000; as `scontrol update` of a job with time_limit=60 | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
