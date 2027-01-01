---
layout: script
title: "Copy QOS priority into the site factor"
seo_title: "Copy QOS priority into the site factor - Slurm job_submit.lua"
description: "Set the site factor to a multiple of the job's QOS priority. Handy when you want QOS to count twice as much for one class of job without retuning..."
summary: "Set the site factor to a multiple of the job's QOS priority. Handy when you want QOS to count twice as much for one class of job without retuning PriorityWeightQOS for everyone."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "site-factor-from-qos-priority.lua"
download: /assets/slurm-lua/site-factor-from-qos-priority.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua copy qos priority into the site factor", "slurm priority, nice and holds", "site factor from qos priority"]
related:
  - { slug: site-factor-debug-partition, title: "Boost jobs in the debug partition" }
  - { slug: hold-jobs-for-listed-users, title: "Submit jobs from listed users in held state" }
  - { slug: cap-user-nice, title: "Cap how much nice a user can add" }
  - { slug: deprioritize-gpu-hoarding, title: "Add nice to jobs asking for many GPUs" }
  - { slug: limit-high-priority-qos-size, title: "Limit the size of jobs in a high-priority QOS" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download site-factor-from-qos-priority.lua](/assets/slurm-lua/site-factor-from-qos-priority.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  site-factor-from-qos-priority.lua
  Copy QOS priority into the site factor

  Set the site factor to a multiple of the job's QOS priority. Handy when
  you want QOS to count twice as much for one class of job without retuning
  PriorityWeightQOS for everyone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/site-factor-from-qos-priority/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MULTIPLIER = 10

local function check(job_desc, part_list, uid, job_rec)
  local qos = job_desc.qos or job_desc.default_qos
  if qos == nil then return slurm.SUCCESS end
  local prio = slurm.get_qos_priority(qos)
  if prio > 0 then job_desc.site_factor = prio * MULTIPLIER end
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
| `MULTIPLIER` | `10` |  |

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
| qos = "high"; QOS priorities high=100 | accepted; site_factor = 1000 |
| qos = "low" | accepted; site_factor left unset |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Has no effect unless PriorityWeightSite is set in slurm.conf.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
