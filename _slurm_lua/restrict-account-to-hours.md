---
layout: script
title: "Limit an account to set hours of the day"
seo_title: "Limit an account to set hours of the day (job_submit.lua)"
description: "Accept jobs from selected accounts only during a daily window, such as a teaching account that should run during lab sessions and not compete with..."
summary: "Accept jobs from selected accounts only during a daily window, such as a teaching account that should run during lab sessions and not compete with research overnight."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-account-to-hours.lua"
download: /assets/slurm-lua/restrict-account-to-hours.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit an account to set hours of the day", "slurm maintenance windows and time-of-day rules", "restrict account to hours"]
related:
  - { slug: warn-allocation-period-end, title: "Remind users before the allocation period ends" }
  - { slug: weekend-relaxed-time-cap, title: "Allow longer jobs at weekends" }
  - { slug: block-submissions-flag-file, title: "Close the queue with a flag file" }
  - { slug: hold-submissions-flag-file, title: "Accept but hold jobs while a flag file exists" }
  - { slug: jobcomp-gpu-hours-ledger, title: "Keep a GPU-hours ledger by account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-account-to-hours.lua](/assets/slurm-lua/restrict-account-to-hours.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-account-to-hours.lua
  Limit an account to set hours of the day

  Accept jobs from selected accounts only during a daily window, such as a
  teaching account that should run during lab sessions and not compete with
  research overnight.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-account-to-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HOURS = { teaching = { 9, 17 } } -- account -> { first hour, hour it closes }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local window = HOURS[job_desc.account or job_desc.default_account or ""]
  if window == nil then return slurm.SUCCESS end
  local hour = tonumber(os.date("%H"))
  if hour < window[1] or hour >= window[2] then
    return reject("Account %s can submit between %d:00 and %d:00.", job_desc.account or job_desc.default_account, window[1], window[2])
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
| `HOURS` | `{ teaching = { 9, 17 } }` | account -> { first hour, hour it closes } |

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
| account = "teaching" | accepted |
| account = "teaching"; at Fri 2027-01-01 21:00 UTC | rejected (slurm.ERROR) |
| account = "physics"; at Fri 2027-01-01 21:00 UTC | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
