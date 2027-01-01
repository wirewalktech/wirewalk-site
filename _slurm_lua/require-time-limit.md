---
layout: script
title: "Require a time limit on every Slurm job"
seo_title: "Require a time limit on every Slurm job (job_submit.lua)"
description: "Reject jobs submitted without --time. Backfill can only plan around jobs whose walltime it knows, so jobs that silently inherit the partition maximum make..."
summary: "Reject jobs submitted without --time. Backfill can only plan around jobs whose walltime it knows, so jobs that silently inherit the partition maximum make the whole queue slower."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-time-limit.lua"
download: /assets/slurm-lua/require-time-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a time limit on every slurm job", "slurm walltime and time limits", "require time limit"]
related:
  - { slug: cap-time-limit, title: "Cap Slurm job time limits cluster-wide" }
  - { slug: clamp-time-limit, title: "Lower oversized time limits instead of rejecting" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
  - { slug: reject-unlimited-time, title: "Reject jobs that ask for unlimited time" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-time-limit.lua](/assets/slurm-lua/require-time-limit.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-time-limit.lua
  Require a time limit on every Slurm job

  Reject jobs submitted without --time. Backfill can only plan around jobs
  whose walltime it knows, so jobs that silently inherit the partition
  maximum make the whole queue slower.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.time_limit == slurm.NO_VAL then
    return reject("No time limit given. Add --time=HH:MM:SS (or D-HH:MM) to your submission.")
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
| a request with nothing set | rejected (slurm.ERROR) |
| time_limit = 90 | accepted |
| time_limit = INFINITE | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Users can still ask for the partition maximum. Pair this with a cap if that is a problem.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
