---
layout: script
title: "Reject node ranges such as -N 2-8"
seo_title: "Reject node ranges such as -N 2-8 - Slurm job_submit.lua"
description: "Refuse jobs whose minimum and maximum node counts differ. Applications that size their MPI layout from the script break when Slurm picks a different count..."
summary: "Refuse jobs whose minimum and maximum node counts differ. Applications that size their MPI layout from the script break when Slurm picks a different count each time."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-fixed-node-count.lua"
download: /assets/slurm-lua/require-fixed-node-count.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject node ranges such as -n 2-8", "slurm cpu, task and node counts", "require fixed node count"]
related:
  - { slug: reject-fewer-tasks-than-nodes, title: "Reject jobs with fewer tasks than nodes" }
  - { slug: single-node-partition-guard, title: "Keep multi-node jobs out of serial partitions" }
  - { slug: require-tasks-on-multi-node-jobs, title: "Require a task count on multi-node jobs" }
  - { slug: cap-ntasks-per-node, title: "Cap --ntasks-per-node at the node core count" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-fixed-node-count.lua](/assets/slurm-lua/require-fixed-node-count.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-fixed-node-count.lua
  Reject node ranges such as -N 2-8

  Refuse jobs whose minimum and maximum node counts differ. Applications
  that size their MPI layout from the script break when Slurm picks a
  different count each time.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-fixed-node-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local lo, hi = job_desc.min_nodes, job_desc.max_nodes
  if lo ~= slurm.NO_VAL and hi ~= slurm.NO_VAL and hi ~= 0 and lo ~= hi then
    return reject("Node ranges (-N %d-%d) are not accepted here. Ask for one node count.", lo, hi)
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
| min_nodes = 2; max_nodes = 8 | rejected (slurm.ERROR) |
| min_nodes = 4; max_nodes = 4 | accepted |
| min_nodes = 4 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
