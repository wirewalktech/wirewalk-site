---
layout: script
title: "Warn when a job is longer than its reservation"
seo_title: "Warn when a job is longer than its reservation"
description: "Tell the user when the job's time limit runs past the end of the reservation it names. Such a job never starts inside the reservation and the reason shown..."
summary: "Tell the user when the job's time limit runs past the end of the reservation it names. Such a job never starts inside the reservation and the reason shown is not obvious."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-job-outlasts-reservation.lua"
download: /assets/slurm-lua/warn-job-outlasts-reservation.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when a job is longer than its reservation", "slurm reservations and licenses", "warn job outlasts reservation"]
related:
  - { slug: partition-from-reservation, title: "Set the partition from the reservation" }
  - { slug: warn-upcoming-maintenance, title: "Warn when a job overlaps a maintenance reservation" }
  - { slug: require-license-for-application, title: "Require a license request for licensed software" }
  - { slug: validate-license-names, title: "Reject unknown license names" }
  - { slug: reject-time-min-above-limit, title: "Reject --time-min larger than --time" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-job-outlasts-reservation.lua](/assets/slurm-lua/warn-job-outlasts-reservation.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-job-outlasts-reservation.lua
  Warn when a job is longer than its reservation

  Tell the user when the job's time limit runs past the end of the
  reservation it names. Such a job never starts inside the reservation and
  the reason shown is not obvious.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-job-outlasts-reservation/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local resv = job_desc.reservation and slurm.reservations[job_desc.reservation]
  local t = job_desc.time_limit
  if resv == nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  local start = math.max(os.time(), resv.start_time)
  local remaining = math.floor((resv.end_time - start) / 60)
  if t == slurm.INFINITE or t > remaining then
    note("Reservation %s has %d minutes left but this job asks for more. It will not start unless you lower --time.",
         job_desc.reservation, math.max(0, remaining))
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
| reservation = "r1"; time_limit = 600; reservation r1 exists | accepted; message contains "60 minutes left" |
| reservation = "r1"; time_limit = 30; reservation r1 exists | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
