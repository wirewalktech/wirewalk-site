---
layout: script
title: "Limit how many jobs one job may depend on"
seo_title: "Limit how many jobs one job may depend on (job_submit.lua)"
description: "Reject dependency lists longer than a set number of job ids. Very long lists are expensive for the scheduler to re-evaluate on every pass."
summary: "Reject dependency lists longer than a set number of job ids. Very long lists are expensive for the scheduler to re-evaluate on every pass."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-dependency-count.lua"
download: /assets/slurm-lua/cap-dependency-count.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit how many jobs one job may depend on", "slurm job arrays and dependencies", "cap dependency count"]
related:
  - { slug: kill-jobs-with-invalid-dependency, title: "Cancel jobs whose dependency can never be met" }
  - { slug: restrict-dependency-types, title: "Allow only selected dependency types" }
  - { slug: reject-dependency-on-missing-job, title: "Reject dependencies on jobs that do not exist" }
  - { slug: dependency-same-user-only, title: "Allow dependencies only on your own jobs" }
  - { slug: cap-partition-list-length, title: "Limit how many partitions a job may list" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-dependency-count.lua](/assets/slurm-lua/cap-dependency-count.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-dependency-count.lua
  Limit how many jobs one job may depend on

  Reject dependency lists longer than a set number of job ids. Very long
  lists are expensive for the scheduler to re-evaluate on every pass.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-dependency-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_DEPENDENCIES = 50

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  local ids = 0
  for _ in dep:gmatch("%d+[_%d]*") do ids = ids + 1 end
  if ids > MAX_DEPENDENCIES then
    return reject("%d job ids in --dependency; at most %d are allowed. Use a job array or singleton instead.", ids, MAX_DEPENDENCIES)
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
| `MAX_DEPENDENCIES` | `50` |  |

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
| dependency = "afterok:100:101:102:103:104:105:106:107:108:109…" | rejected (slurm.ERROR) |
| dependency = "afterok:1:2:3" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
