---
layout: script
title: "Warn when a job overlaps a maintenance reservation"
seo_title: "Warn when a job overlaps a maintenance reservation"
description: "Compare the job's time limit with the start of the next maintenance reservation and tell the user when it cannot finish in time, along with the longest..."
summary: "Compare the job's time limit with the start of the next maintenance reservation and tell the user when it cannot finish in time, along with the longest limit that would still fit."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-upcoming-maintenance.lua"
download: /assets/slurm-lua/warn-upcoming-maintenance.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when a job overlaps a maintenance reservation", "slurm reservations and licenses", "warn upcoming maintenance"]
related:
  - { slug: require-license-for-application, title: "Require a license request for licensed software" }
  - { slug: validate-license-names, title: "Reject unknown license names" }
  - { slug: cap-license-count, title: "Cap licenses requested per job" }
  - { slug: add-filesystem-license, title: "Add a filesystem license to every job" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-upcoming-maintenance.lua](/assets/slurm-lua/warn-upcoming-maintenance.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-upcoming-maintenance.lua
  Warn when a job overlaps a maintenance reservation

  Compare the job's time limit with the start of the next maintenance
  reservation and tell the user when it cannot finish in time, along with
  the longest limit that would still fit.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-upcoming-maintenance/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAINT_WORD = "maint" -- reservations whose name contains this are treated as maintenance

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL or job_desc.reservation ~= nil then return slurm.SUCCESS end
  local now = os.time()
  for name, resv in pairs(slurm.reservations) do
    if name:lower():find(MAINT_WORD, 1, true) and resv.start_time > now then
      local fits = math.floor((resv.start_time - now) / 60)
      if t == slurm.INFINITE or t > fits then
        note("Maintenance (%s) starts %s. This job cannot finish before then and will wait until it is over. To run sooner, use --time=%d or less.",
             name, os.date("%Y-%m-%d %H:%M", resv.start_time), fits)
        return slurm.SUCCESS
      end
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
| `MAINT_WORD` | `"maint"` | reservations whose name contains this are treated as maintenance |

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
| time_limit = 600; reservation maint-jan exists | accepted; message contains "--time=120 or less" |
| time_limit = 60; reservation maint-jan exists | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
