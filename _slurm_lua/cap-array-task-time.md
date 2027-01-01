---
layout: script
title: "Cap the time limit of array tasks"
seo_title: "Cap the time limit of array tasks - Slurm job_submit.lua"
description: "Require array tasks to be short. Arrays are for many small pieces of work; long tasks multiplied by thousands turn into a reservation of the whole cluster."
summary: "Require array tasks to be short. Arrays are for many small pieces of work; long tasks multiplied by thousands turn into a reservation of the whole cluster."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-array-task-time.lua"
download: /assets/slurm-lua/cap-array-task-time.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap the time limit of array tasks", "slurm job arrays and dependencies", "cap array task time"]
related:
  - { slug: cap-array-total-cpus, title: "Cap total CPUs across a job array" }
  - { slug: validate-dependency-syntax, title: "Validate --dependency strings at submit time" }
  - { slug: cap-dependency-count, title: "Limit how many jobs one job may depend on" }
  - { slug: kill-jobs-with-invalid-dependency, title: "Cancel jobs whose dependency can never be met" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-array-task-time.lua](/assets/slurm-lua/cap-array-task-time.lua){: .download-link} 53 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-array-task-time.lua
  Cap the time limit of array tasks

  Require array tasks to be short. Arrays are for many small pieces of work;
  long tasks multiplied by thousands turn into a reservation of the whole
  cluster.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-array-task-time/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TASK_MINUTES = 720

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
  if job_desc.array_inx == nil then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or t == slurm.INFINITE or t > MAX_TASK_MINUTES then
    return reject("Array tasks must set --time of %s or less.", fmt_time(MAX_TASK_MINUTES))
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
| `MAX_TASK_MINUTES` | `720` |  |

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
| array_inx = "1-10"; time_limit = 1000 | rejected (slurm.ERROR) |
| array_inx = "1-10" | rejected (slurm.ERROR) |
| array_inx = "1-10"; time_limit = 60 | accepted |
| time_limit = 5000 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
