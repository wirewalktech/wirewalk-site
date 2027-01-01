---
layout: script
title: "Reject jobs with fewer tasks than nodes"
seo_title: "Reject jobs with fewer tasks than nodes - Slurm job_submit.lua"
description: "Catch -N larger than -n. At least one node would have nothing to run, which is nearly always a mix-up between nodes and tasks."
summary: "Catch -N larger than -n. At least one node would have nothing to run, which is nearly always a mix-up between nodes and tasks."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-fewer-tasks-than-nodes.lua"
download: /assets/slurm-lua/reject-fewer-tasks-than-nodes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs with fewer tasks than nodes", "slurm cpu, task and node counts", "reject fewer tasks than nodes"]
related:
  - { slug: single-node-partition-guard, title: "Keep multi-node jobs out of serial partitions" }
  - { slug: require-tasks-on-multi-node-jobs, title: "Require a task count on multi-node jobs" }
  - { slug: cap-ntasks-per-node, title: "Cap --ntasks-per-node at the node core count" }
  - { slug: round-cpus-to-whole-cores, title: "Round CPUs per task up to whole cores" }
  - { slug: reject-time-min-above-limit, title: "Reject --time-min larger than --time" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-fewer-tasks-than-nodes.lua](/assets/slurm-lua/reject-fewer-tasks-than-nodes.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-fewer-tasks-than-nodes.lua
  Reject jobs with fewer tasks than nodes

  Catch -N larger than -n. At least one node would have nothing to run,
  which is nearly always a mix-up between nodes and tasks.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-fewer-tasks-than-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tasks, nodes = job_desc.num_tasks, job_desc.min_nodes
  if tasks ~= slurm.NO_VAL and nodes ~= slurm.NO_VAL and tasks > 0 and tasks < nodes then
    return reject("%d nodes requested for only %d tasks. Check -N and -n.", nodes, tasks)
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
| num_tasks = 2; min_nodes = 4 | rejected (slurm.ERROR) |
| num_tasks = 4; min_nodes = 4 | accepted |
| min_nodes = 4 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
