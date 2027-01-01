---
layout: script
title: "Cap pending and running jobs per user"
seo_title: "Cap pending and running jobs per user - Slurm job_submit.lua"
description: "Reject a submission when the user already has more than a set number of jobs in the queue, counted from the controller's job table."
summary: "Reject a submission when the user already has more than a set number of jobs in the queue, counted from the controller's job table. A plugin-side stand-in for MaxSubmitJobs."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-queued-jobs-per-user.lua"
download: /assets/slurm-lua/cap-queued-jobs-per-user.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap pending and running jobs per user", "slurm user and group access", "cap queued jobs per user"]
related:
  - { slug: require-training-for-partition, title: "Require training before using a partition" }
  - { slug: block-users-over-quota, title: "Reject jobs from users over their storage quota" }
  - { slug: restrict-partition-to-gids, title: "Restrict partitions by primary group id" }
  - { slug: confine-guest-accounts, title: "Confine guest users to one partition" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-queued-jobs-per-user.lua](/assets/slurm-lua/cap-queued-jobs-per-user.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-queued-jobs-per-user.lua
  Cap pending and running jobs per user

  Reject a submission when the user already has more than a set number of
  jobs in the queue, counted from the controller's job table. A plugin-side
  stand-in for MaxSubmitJobs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-queued-jobs-per-user/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_JOBS = 1000

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local mine = 0
  for _, job in pairs(slurm.jobs) do
    if job.user_id == job_desc.user_id then mine = mine + 1 end
  end
  if mine >= MAX_JOBS and uid ~= 0 then
    return reject("You already have %d jobs in the queue; the limit is %d.", mine, MAX_JOBS)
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
| `MAX_JOBS` | `1000` |  |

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
| a request with nothing set; 1001 jobs already in the queue | rejected (slurm.ERROR) |
| a request with nothing set; 2 jobs already in the queue | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Walking slurm.jobs on every submission is slow on busy controllers. Prefer MaxSubmitJobs on the association or QOS when accounting is available.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
