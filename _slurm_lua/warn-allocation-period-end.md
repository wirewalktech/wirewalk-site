---
layout: script
title: "Remind users before the allocation period ends"
seo_title: "Remind users before the allocation period ends"
description: "In the last days before usage counters reset, remind each submitter of the date so they are not surprised when priorities and remaining hours change..."
summary: "In the last days before usage counters reset, remind each submitter of the date so they are not surprised when priorities and remaining hours change overnight."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-allocation-period-end.lua"
download: /assets/slurm-lua/warn-allocation-period-end.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua remind users before the allocation period ends", "slurm maintenance windows and time-of-day rules", "warn allocation period end"]
related:
  - { slug: weekend-relaxed-time-cap, title: "Allow longer jobs at weekends" }
  - { slug: block-submissions-flag-file, title: "Close the queue with a flag file" }
  - { slug: hold-submissions-flag-file, title: "Accept but hold jobs while a flag file exists" }
  - { slug: defer-partition-to-night, title: "Defer jobs in a night partition until evening" }
  - { slug: cli-warn-no-output-dir, title: "Remind users that output directories are not created" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-allocation-period-end.lua](/assets/slurm-lua/warn-allocation-period-end.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-allocation-period-end.lua
  Remind users before the allocation period ends

  In the last days before usage counters reset, remind each submitter of the
  date so they are not surprised when priorities and remaining hours change
  overnight.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-allocation-period-end/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PERIOD_END = { year = 2027, month = 1, day = 8, hour = 0 }
local WARN_DAYS = 14

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local days_left = math.floor((os.time(PERIOD_END) - os.time()) / 86400)
  if days_left >= 0 and days_left <= WARN_DAYS then
    note("The current allocation period ends in %d day(s). Unused hours do not carry over.", days_left)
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
| `PERIOD_END` | `{ year = 2027, month = 1, day = 8, hour = 0 }` |  |
| `WARN_DAYS` | `14` |  |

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
| a request with nothing set | accepted; message contains "ends in 6 day" |
| a request with nothing set; at Sun 2026-11-22 16:00 UTC | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
