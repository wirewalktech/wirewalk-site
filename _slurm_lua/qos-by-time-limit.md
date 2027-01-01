---
layout: script
title: "Assign a QOS from the job time limit"
seo_title: "Assign a QOS from the job time limit - Slurm job_submit.lua"
description: "Choose short, normal or long QOS from the time limit when no QOS was requested, so shorter jobs get the higher priority their QOS carries automatically."
summary: "Choose short, normal or long QOS from the time limit when no QOS was requested, so shorter jobs get the higher priority their QOS carries automatically."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "qos-by-time-limit.lua"
download: /assets/slurm-lua/qos-by-time-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua assign a qos from the job time limit", "slurm accounts, qos and wckeys", "qos by time limit"]
related:
  - { slug: explain-qos-not-allowed, title: "Explain which QOS a user may request" }
  - { slug: block-suspended-associations, title: "Reject jobs from associations marked suspended" }
  - { slug: restrict-qos-to-accounts, title: "Restrict a QOS to listed accounts" }
  - { slug: require-wckey, title: "Require a WCKey on every job" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download qos-by-time-limit.lua](/assets/slurm-lua/qos-by-time-limit.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  qos-by-time-limit.lua
  Assign a QOS from the job time limit

  Choose short, normal or long QOS from the time limit when no QOS was
  requested, so shorter jobs get the higher priority their QOS carries
  automatically.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/qos-by-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHORT_MAX = 60 -- minutes; at or below this the job is "short"
local NORMAL_MAX = 1440 -- minutes; above this the job is "long"

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if job_desc.qos ~= nil or t == slurm.NO_VAL then return slurm.SUCCESS end
  if t ~= slurm.INFINITE and t <= SHORT_MAX then job_desc.qos = "short"
  elseif t ~= slurm.INFINITE and t <= NORMAL_MAX then job_desc.qos = "normal"
  else job_desc.qos = "long" end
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
| `SHORT_MAX` | `60` | minutes; at or below this the job is "short" |
| `NORMAL_MAX` | `1440` | minutes; above this the job is "long" |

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
| time_limit = 30 | accepted; qos = "short" |
| time_limit = 600 | accepted; qos = "normal" |
| time_limit = 5000 | accepted; qos = "long" |
| time_limit = INFINITE | accepted; qos = "long" |
| a request with nothing set | accepted; qos left unset |
| time_limit = 30; qos = "x" | accepted; qos = "x" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 6 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
