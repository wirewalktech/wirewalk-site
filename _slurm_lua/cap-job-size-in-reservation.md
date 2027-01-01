---
layout: script
title: "Cap job size inside shared reservations"
seo_title: "Cap job size inside shared reservations - Slurm job_submit.lua"
description: "Limit CPUs and time for jobs in reservations shared by a group, such as a workshop, so every participant gets a turn."
summary: "Limit CPUs and time for jobs in reservations shared by a group, such as a workshop, so every participant gets a turn."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-job-size-in-reservation.lua"
download: /assets/slurm-lua/cap-job-size-in-reservation.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap job size inside shared reservations", "slurm reservations and licenses", "cap job size in reservation"]
related:
  - { slug: validate-reservation-exists, title: "Reject jobs naming a reservation that does not exist" }
  - { slug: auto-join-user-reservation, title: "Put users into their reservation automatically" }
  - { slug: warn-job-outlasts-reservation, title: "Warn when a job is longer than its reservation" }
  - { slug: partition-from-reservation, title: "Set the partition from the reservation" }
  - { slug: reject-mem-zero, title: "Reject --mem=0 on shared partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-job-size-in-reservation.lua](/assets/slurm-lua/cap-job-size-in-reservation.lua){: .download-link} 60 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-job-size-in-reservation.lua
  Cap job size inside shared reservations

  Limit CPUs and time for jobs in reservations shared by a group, such as a
  workshop, so every participant gets a turn.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-job-size-in-reservation/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NAME_PATTERN = "^course"
local MAX_CPUS = 8
local MAX_MINUTES = 30

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.reservation
  if name == nil or not name:match(NAME_PATTERN) then return slurm.SUCCESS end
  if cpu_count(job_desc) > MAX_CPUS then
    return reject("Jobs in reservation %s are limited to %d CPUs.", name, MAX_CPUS)
  end
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > MAX_MINUTES) then
    return reject("Jobs in reservation %s are limited to %d minutes.", name, MAX_MINUTES)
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
| `NAME_PATTERN` | `"^course"` |  |
| `MAX_CPUS` | `8` |  |
| `MAX_MINUTES` | `30` |  |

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
| reservation = "course-a"; num_tasks = 64 | rejected (slurm.ERROR) |
| reservation = "course-a"; time_limit = 600 | rejected (slurm.ERROR) |
| reservation = "course-a"; num_tasks = 4; time_limit = 20 | accepted |
| num_tasks = 64 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
