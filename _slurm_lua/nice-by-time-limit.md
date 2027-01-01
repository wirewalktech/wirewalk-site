---
layout: script
title: "Scale nice value with requested walltime"
seo_title: "Scale nice value with requested walltime (job_submit.lua)"
description: "Add nice points in proportion to the hours requested, so that among otherwise equal jobs the shorter ones go first."
summary: "Add nice points in proportion to the hours requested, so that among otherwise equal jobs the shorter ones go first."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "nice-by-time-limit.lua"
download: /assets/slurm-lua/nice-by-time-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua scale nice value with requested walltime", "slurm priority, nice and holds", "nice by time limit"]
related:
  - { slug: site-factor-from-qos-priority, title: "Copy QOS priority into the site factor" }
  - { slug: site-factor-debug-partition, title: "Boost jobs in the debug partition" }
  - { slug: hold-jobs-for-listed-users, title: "Submit jobs from listed users in held state" }
  - { slug: cap-user-nice, title: "Cap how much nice a user can add" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download nice-by-time-limit.lua](/assets/slurm-lua/nice-by-time-limit.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  nice-by-time-limit.lua
  Scale nice value with requested walltime

  Add nice points in proportion to the hours requested, so that among
  otherwise equal jobs the shorter ones go first.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-by-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NICE_PER_HOUR = 2
local MAX_HOURS = 168 -- stop counting after a week

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if job_desc.nice ~= slurm.NO_VAL or t == slurm.NO_VAL then return slurm.SUCCESS end
  local hours = MAX_HOURS
  if t ~= slurm.INFINITE then hours = math.min(MAX_HOURS, math.floor(t / 60)) end
  if hours > 0 then job_desc.nice = slurm.NICE_OFFSET + hours * NICE_PER_HOUR end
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
| `NICE_PER_HOUR` | `2` |  |
| `MAX_HOURS` | `168` | stop counting after a week |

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
| time_limit = 600 | accepted; nice = 2147483668 |
| time_limit = INFINITE | accepted; nice = 2147483984 |
| time_limit = 30 | accepted; nice left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
