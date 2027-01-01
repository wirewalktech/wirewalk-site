---
layout: script
title: "Allow dependencies only on your own jobs"
seo_title: "Allow dependencies only on your own jobs (job_submit.lua)"
description: "Reject a dependency on another user's job. It is rarely intended and lets one user's cancelled job strand someone else's work."
summary: "Reject a dependency on another user's job. It is rarely intended and lets one user's cancelled job strand someone else's work."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "dependency-same-user-only.lua"
download: /assets/slurm-lua/dependency-same-user-only.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua allow dependencies only on your own jobs", "slurm job arrays and dependencies", "dependency same user only"]
related:
  - { slug: reject-unparseable-array-spec, title: "Reject malformed --array specifications" }
  - { slug: warn-single-task-array, title: "Point out arrays with a single task" }
  - { slug: cap-array-size, title: "Cap the number of tasks in a job array" }
  - { slug: require-array-throttle, title: "Require a concurrency limit on large arrays" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download dependency-same-user-only.lua](/assets/slurm-lua/dependency-same-user-only.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  dependency-same-user-only.lua
  Allow dependencies only on your own jobs

  Reject a dependency on another user's job. It is rarely intended and lets
  one user's cancelled job strand someone else's work.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/dependency-same-user-only/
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
  if dep == nil or uid == 0 then return slurm.SUCCESS end
  for id in dep:gmatch(":(%d+)") do
    local other = slurm.jobs[id]
    if other ~= nil and other.user_id ~= job_desc.user_id then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Job %s belongs to another user; you can only depend on your own jobs.", id)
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
| dependency = "afterok:500"; 1 job already in the queue | rejected (slurm.ESLURM_DEPENDENCY) |
| dependency = "afterok:500"; 1 job already in the queue | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
