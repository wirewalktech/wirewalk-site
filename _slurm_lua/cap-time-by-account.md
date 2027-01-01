---
layout: script
title: "Cap time limits by charge account"
seo_title: "Cap time limits by charge account - Slurm job_submit.lua"
description: "Apply different maximum time limits to different accounts, with a default for everyone else."
summary: "Apply different maximum time limits to different accounts, with a default for everyone else. Simpler than one QOS per account when walltime is the only thing that differs."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-time-by-account.lua"
download: /assets/slurm-lua/cap-time-by-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap time limits by charge account", "slurm walltime and time limits", "cap time by account"]
related:
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
  - { slug: limit-begin-time-horizon, title: "Limit how far ahead --begin can defer a job" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
  - { slug: default-time-limit-by-qos, title: "Set a default time limit from the QOS" }
  - { slug: cap-memory-by-account, title: "Cap per-node memory by charge account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-time-by-account.lua](/assets/slurm-lua/cap-time-by-account.lua){: .download-link} 63 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-time-by-account.lua
  Cap time limits by charge account

  Apply different maximum time limits to different accounts, with a default
  for everyone else. Simpler than one QOS per account when walltime is the
  only thing that differs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-time-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { ["ai-lab"] = 4320, trial = 240 } -- minutes, by account
local DEFAULT_CAP = 1440 -- minutes, for accounts not listed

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
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account
  local cap = CAPS[account] or DEFAULT_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Account %s is limited to %s per job.", account or "(none)", fmt_time(cap))
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  local account = job_desc.account or job_rec.account
  local cap = CAPS[account] or DEFAULT_CAP
  if t == slurm.INFINITE or t > cap then
    return reject("Account %s is limited to %s per job.", account or "(none)", fmt_time(cap))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `CAPS` | `{ ["ai-lab"] = 4320, trial = 240 }` | minutes, by account |
| `DEFAULT_CAP` | `1440` | minutes, for accounts not listed |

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
| account = "trial"; time_limit = 300 | rejected (slurm.ERROR) |
| account = "ai-lab"; time_limit = 4000 | accepted |
| time_limit = 1441 | rejected (slurm.ERROR) |
| time_limit = 1440 | accepted |
| time_limit = 300; as `scontrol update` of a job with account="trial" | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
