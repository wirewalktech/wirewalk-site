---
layout: script
title: "Reject jobs naming a reservation that does not exist"
seo_title: "Reject jobs naming a reservation that does not exist"
description: "Look the reservation name up in the controller's list and reject unknown names with the list of current ones."
summary: "Look the reservation name up in the controller's list and reject unknown names with the list of current ones. Catches stale --reservation lines left in scripts after a workshop."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "validate-reservation-exists.lua"
download: /assets/slurm-lua/validate-reservation-exists.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs naming a reservation that does not exist", "slurm reservations and licenses", "validate reservation exists"]
related:
  - { slug: auto-join-user-reservation, title: "Put users into their reservation automatically" }
  - { slug: warn-job-outlasts-reservation, title: "Warn when a job is longer than its reservation" }
  - { slug: partition-from-reservation, title: "Set the partition from the reservation" }
  - { slug: warn-upcoming-maintenance, title: "Warn when a job overlaps a maintenance reservation" }
  - { slug: reject-dependency-on-missing-job, title: "Reject dependencies on jobs that do not exist" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download validate-reservation-exists.lua](/assets/slurm-lua/validate-reservation-exists.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  validate-reservation-exists.lua
  Reject jobs naming a reservation that does not exist

  Look the reservation name up in the controller's list and reject unknown
  names with the list of current ones. Catches stale --reservation lines
  left in scripts after a workshop.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-reservation-exists/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.reservation
  if name == nil then return slurm.SUCCESS end
  for one in name:gmatch("[^,]+") do
    if slurm.reservations[one] ~= nil then return slurm.SUCCESS end
  end
  local names = {}
  for n in pairs(slurm.reservations) do names[#names + 1] = n end
  table.sort(names)
  return reject_with(slurm.ESLURM_RESERVATION_INVALID, "Reservation '%s' does not exist. Current reservations: %s.",
                     name, #names > 0 and table.concat(names, ", ") or "none")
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
| reservation = "workshop"; reservation maint exists | rejected (slurm.ESLURM_RESERVATION_INVALID) |
| reservation = "workshop"; reservation workshop exists | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
