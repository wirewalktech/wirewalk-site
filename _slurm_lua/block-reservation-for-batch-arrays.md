---
layout: script
title: "Keep job arrays out of course reservations"
seo_title: "Keep job arrays out of course reservations (job_submit.lua)"
description: "Reject job arrays submitted into training reservations. One participant's thousand-task array would take the nodes set aside for the whole class."
summary: "Reject job arrays submitted into training reservations. One participant's thousand-task array would take the nodes set aside for the whole class."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-reservation-for-batch-arrays.lua"
download: /assets/slurm-lua/block-reservation-for-batch-arrays.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua keep job arrays out of course reservations", "slurm reservations and licenses", "block reservation for batch arrays"]
related:
  - { slug: cap-job-size-in-reservation, title: "Cap job size inside shared reservations" }
  - { slug: validate-reservation-exists, title: "Reject jobs naming a reservation that does not exist" }
  - { slug: auto-join-user-reservation, title: "Put users into their reservation automatically" }
  - { slug: warn-job-outlasts-reservation, title: "Warn when a job is longer than its reservation" }
  - { slug: single-node-partition-guard, title: "Keep multi-node jobs out of serial partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-reservation-for-batch-arrays.lua](/assets/slurm-lua/block-reservation-for-batch-arrays.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-reservation-for-batch-arrays.lua
  Keep job arrays out of course reservations

  Reject job arrays submitted into training reservations. One participant's
  thousand-task array would take the nodes set aside for the whole class.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-reservation-for-batch-arrays/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NAME_PATTERN = "^course"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.reservation
  if name ~= nil and job_desc.array_inx ~= nil and name:match(NAME_PATTERN) then
    return reject("Job arrays are not allowed in reservation %s.", name)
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
| reservation = "course-mpi"; array_inx = "1-100" | rejected (slurm.ERROR) |
| reservation = "course-mpi" | accepted |
| reservation = "bench"; array_inx = "1-100" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
