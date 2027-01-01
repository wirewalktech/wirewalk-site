---
layout: script
title: "Cap node-hours per Slurm job"
seo_title: "Cap node-hours per Slurm job (job_submit.lua)"
description: "Limit nodes multiplied by walltime for a single job. Large jobs may run, and long jobs may run, but not both at once, which keeps one submission from..."
summary: "Limit nodes multiplied by walltime for a single job. Large jobs may run, and long jobs may run, but not both at once, which keeps one submission from reserving the machine for days."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-node-hours.lua"
download: /assets/slurm-lua/cap-node-hours.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap node-hours per slurm job", "slurm walltime and time limits", "cap node hours"]
related:
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
  - { slug: cap-mem-per-node, title: "Cap memory per node on Slurm jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-node-hours.lua](/assets/slurm-lua/cap-node-hours.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-node-hours.lua
  Cap node-hours per Slurm job

  Limit nodes multiplied by walltime for a single job. Large jobs may run,
  and long jobs may run, but not both at once, which keeps one submission
  from reserving the machine for days.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-node-hours/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_NODE_HOURS = 2000 -- per job

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  if t == slurm.INFINITE then return reject("Give a real time limit so node-hours can be checked.") end
  local node_hours = node_count(job_desc) * t / 60
  if node_hours > MAX_NODE_HOURS then
    return reject("This job asks for %d node-hours; the limit is %d. Use fewer nodes or less time.",
                  math.floor(node_hours), MAX_NODE_HOURS)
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
| `MAX_NODE_HOURS` | `2000` | per job |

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
| min_nodes = 100; time_limit = 1440 | rejected (slurm.ERROR) |
| min_nodes = 10; time_limit = 1440 | accepted |
| time_limit = 2880 | accepted |
| min_nodes = 2; time_limit = INFINITE | rejected (slurm.ERROR) |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Uses the minimum node count. A job submitted with a range such as -N 2-64 is judged on 2.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
