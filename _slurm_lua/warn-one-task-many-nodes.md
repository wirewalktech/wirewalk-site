---
layout: script
title: "Warn about multi-node jobs with a single task"
seo_title: "Warn about multi-node jobs with a single task (job_submit.lua)"
description: "Accept but flag a job that asks for several nodes and exactly one task. The extra nodes sit idle unless the script launches work on them itself."
summary: "Accept but flag a job that asks for several nodes and exactly one task. The extra nodes sit idle unless the script launches work on them itself."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-one-task-many-nodes.lua"
download: /assets/slurm-lua/warn-one-task-many-nodes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn about multi-node jobs with a single task", "slurm cpu, task and node counts", "warn one task many nodes"]
related:
  - { slug: cap-mincpus-per-node, title: "Cap --mincpus at the node core count" }
  - { slug: cap-cpus-per-task-by-partition, title: "Cap CPUs per task by partition" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
  - { slug: cap-total-cpus, title: "Cap total CPUs per Slurm job" }
  - { slug: warn-no-launcher-in-multinode-script, title: "Warn when a multi-node script never calls srun" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-one-task-many-nodes.lua](/assets/slurm-lua/warn-one-task-many-nodes.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-one-task-many-nodes.lua
  Warn about multi-node jobs with a single task

  Accept but flag a job that asks for several nodes and exactly one task.
  The extra nodes sit idle unless the script launches work on them itself.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-one-task-many-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if node_count(job_desc) > 1 and job_desc.num_tasks == 1 then
    note("You asked for %d nodes but one task. Only the first node will be used unless your script starts more work with srun.",
         node_count(job_desc))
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
| min_nodes = 4; num_tasks = 1 | accepted; message contains "one task" |
| min_nodes = 4; num_tasks = 64 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
