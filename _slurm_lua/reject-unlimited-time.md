---
layout: script
title: "Reject jobs that ask for unlimited time"
seo_title: "Reject jobs that ask for unlimited time - Slurm job_submit.lua"
description: "Refuse --time=UNLIMITED (and --time=0, which means the same). Partitions with MaxTime=INFINITE otherwise accept jobs that never end and can never be..."
summary: "Refuse --time=UNLIMITED (and --time=0, which means the same). Partitions with MaxTime=INFINITE otherwise accept jobs that never end and can never be backfilled around."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-unlimited-time.lua"
download: /assets/slurm-lua/reject-unlimited-time.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs that ask for unlimited time", "slurm walltime and time limits", "reject unlimited time"]
related:
  - { slug: round-time-limit-up, title: "Round time limits up to a fixed step" }
  - { slug: time-limit-vs-partition-max, title: "Reject time limits above the partition MaxTime" }
  - { slug: cap-time-by-partition-table, title: "Apply per-partition time caps from a table" }
  - { slug: set-time-min-for-backfill, title: "Set --time-min so backfill can shrink jobs" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-unlimited-time.lua](/assets/slurm-lua/reject-unlimited-time.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-unlimited-time.lua
  Reject jobs that ask for unlimited time

  Refuse --time=UNLIMITED (and --time=0, which means the same). Partitions
  with MaxTime=INFINITE otherwise accept jobs that never end and can never
  be backfilled around.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-unlimited-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.time_limit == slurm.INFINITE then
    return reject("Unlimited time limits are not accepted. Give a real --time value.")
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
| time_limit = INFINITE | rejected (slurm.ERROR) |
| time_limit = 600 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
