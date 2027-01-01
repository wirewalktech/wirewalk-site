---
layout: script
title: "Put users into their reservation automatically"
seo_title: "Put users into their reservation automatically"
description: "When a running reservation lists the submitting user and the job names none, attach the job to it. Course participants do not need to remember --reservation."
summary: "When a running reservation lists the submitting user and the job names none, attach the job to it. Course participants do not need to remember --reservation."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "auto-join-user-reservation.lua"
download: /assets/slurm-lua/auto-join-user-reservation.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua put users into their reservation automatically", "slurm reservations and licenses", "auto join user reservation"]
related:
  - { slug: warn-job-outlasts-reservation, title: "Warn when a job is longer than its reservation" }
  - { slug: partition-from-reservation, title: "Set the partition from the reservation" }
  - { slug: warn-upcoming-maintenance, title: "Warn when a job overlaps a maintenance reservation" }
  - { slug: require-license-for-application, title: "Require a license request for licensed software" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download auto-join-user-reservation.lua](/assets/slurm-lua/auto-join-user-reservation.lua){: .download-link} 66 lines, Lua 5.1 to 5.4.

```lua
--[[
  auto-join-user-reservation.lua
  Put users into their reservation automatically

  When a running reservation lists the submitting user and the job names
  none, attach the job to it. Course participants do not need to remember
  --reservation.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/auto-join-user-reservation/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NAME_PATTERN = "^course" -- only reservations whose name matches are auto-joined

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Split "a,b,c" into { "a", "b", "c" }.
local function split(str, sep)
  local out = {}
  if str == nil then return out end
  for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
    out[#out + 1] = item
  end
  return out
end

local function contains(list, value)
  for _, v in ipairs(list) do
    if v == value then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.reservation ~= nil or job_desc.user_name == nil then return slurm.SUCCESS end
  local now = os.time()
  for name, resv in pairs(slurm.reservations) do
    if name:match(NAME_PATTERN) and resv.start_time <= now and resv.end_time > now and
       contains(split(resv.users or "", ","), job_desc.user_name) then
      job_desc.reservation = name
      note("Job placed in reservation %s.", name)
      return slurm.SUCCESS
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

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `NAME_PATTERN` | `"^course"` | only reservations whose name matches are auto-joined |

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
| user_name = "alice"; reservation course-mpi exists | accepted; reservation = "course-mpi" |
| user_name = "carol"; reservation course-mpi exists | accepted; reservation left unset |
| user_name = "alice"; reservation course-mpi exists | accepted; reservation left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Reservations granted by account rather than by user list are not matched.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
