---
layout: script
title: "Reject dependencies on jobs that do not exist"
seo_title: "Reject dependencies on jobs that do not exist (job_submit.lua)"
description: "Look each dependency job id up in the controller's job table and reject ids it has never heard of, which are usually typos or jobs that were purged long ago."
summary: "Look each dependency job id up in the controller's job table and reject ids it has never heard of, which are usually typos or jobs that were purged long ago."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-dependency-on-missing-job.lua"
download: /assets/slurm-lua/reject-dependency-on-missing-job.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject dependencies on jobs that do not exist", "slurm job arrays and dependencies", "reject dependency on missing job"]
related:
  - { slug: dependency-same-user-only, title: "Allow dependencies only on your own jobs" }
  - { slug: reject-unparseable-array-spec, title: "Reject malformed --array specifications" }
  - { slug: warn-single-task-array, title: "Point out arrays with a single task" }
  - { slug: cap-array-size, title: "Cap the number of tasks in a job array" }
  - { slug: feature-partition-conflicts, title: "Reject features that do not exist in the partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-dependency-on-missing-job.lua](/assets/slurm-lua/reject-dependency-on-missing-job.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-dependency-on-missing-job.lua
  Reject dependencies on jobs that do not exist

  Look each dependency job id up in the controller's job table and reject
  ids it has never heard of, which are usually typos or jobs that were
  purged long ago.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-dependency-on-missing-job/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for id in dep:gmatch(":(%d+)") do
    if slurm.jobs[id] == nil then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Job %s in --dependency is not in the queue (finished long ago, or a typo).", id)
    end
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
| dependency = "afterok:500"; 1 job already in the queue | accepted |
| dependency = "afterok:501"; 1 job already in the queue | rejected (slurm.ESLURM_DEPENDENCY) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Jobs that completed and passed MinJobAge are gone from the table; Slurm itself treats those dependencies as satisfied.
- slurm.jobs is rebuilt when jobs change, which costs time on controllers with very large queues.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
