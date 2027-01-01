---
layout: script
title: "Require a task count on multi-node jobs"
seo_title: "Require a task count on multi-node jobs - Slurm job_submit.lua"
description: "Reject multi-node jobs that set neither --ntasks nor --ntasks-per-node. Slurm would give them one task per node, which is rarely what an MPI user meant."
summary: "Reject multi-node jobs that set neither --ntasks nor --ntasks-per-node. Slurm would give them one task per node, which is rarely what an MPI user meant."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-tasks-on-multi-node-jobs.lua"
download: /assets/slurm-lua/require-tasks-on-multi-node-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a task count on multi-node jobs", "slurm cpu, task and node counts", "require tasks on multi node jobs"]
related:
  - { slug: cap-ntasks-per-node, title: "Cap --ntasks-per-node at the node core count" }
  - { slug: round-cpus-to-whole-cores, title: "Round CPUs per task up to whole cores" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
  - { slug: prefer-min-node-count, title: "Pack jobs onto the fewest nodes" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-tasks-on-multi-node-jobs.lua](/assets/slurm-lua/require-tasks-on-multi-node-jobs.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-tasks-on-multi-node-jobs.lua
  Require a task count on multi-node jobs

  Reject multi-node jobs that set neither --ntasks nor --ntasks-per-node.
  Slurm would give them one task per node, which is rarely what an MPI user
  meant.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-tasks-on-multi-node-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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
  if node_count(job_desc) > 1 and job_desc.num_tasks == slurm.NO_VAL and
     job_desc.ntasks_per_node == slurm.NO_VAL16 then
    return reject("Multi-node jobs must set --ntasks or --ntasks-per-node.")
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
| min_nodes = 4 | rejected (slurm.ERROR) |
| min_nodes = 4; num_tasks = 64 | accepted |
| min_nodes = 4; ntasks_per_node = 16 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
