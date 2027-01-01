---
layout: script
title: "Warn users about very long time limits"
seo_title: "Warn users about very long time limits - Slurm job_submit.lua"
description: "Accept the job but print a reminder when the time limit is longer than a threshold. A cheap nudge toward checkpointing before a node failure costs someone..."
summary: "Accept the job but print a reminder when the time limit is longer than a threshold. A cheap nudge toward checkpointing before a node failure costs someone a week of compute."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-long-time-limit.lua"
download: /assets/slurm-lua/warn-long-time-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn users about very long time limits", "slurm walltime and time limits", "warn long time limit"]
related:
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
  - { slug: limit-begin-time-horizon, title: "Limit how far ahead --begin can defer a job" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
  - { slug: warn-huge-environment, title: "Warn about very large submission environments" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-long-time-limit.lua](/assets/slurm-lua/warn-long-time-limit.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-long-time-limit.lua
  Warn users about very long time limits

  Accept the job but print a reminder when the time limit is longer than a
  threshold. A cheap nudge toward checkpointing before a node failure costs
  someone a week of compute.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-long-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WARN_MINUTES = 3 * 1440 -- warn above this many minutes

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t ~= slurm.NO_VAL and (t == slurm.INFINITE or t > WARN_MINUTES) then
    note("This job may run longer than %s. Make sure it checkpoints; node failures and maintenance will not wait for it.",
         fmt_time(WARN_MINUTES))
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
| `WARN_MINUTES` | `3 * 1440` | warn above this many minutes |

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
| time_limit = 5000 | accepted; message contains "checkpoints" |
| time_limit = 100 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
