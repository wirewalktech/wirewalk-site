---
layout: script
title: "Block --core-spec and --thread-spec"
seo_title: "Block --core-spec and --thread-spec - Slurm job_submit.lua"
description: "Refuse user requests for specialized cores or threads. Those options change how system cores are reserved on the node and should be an administrator decision."
summary: "Refuse user requests for specialized cores or threads. Those options change how system cores are reserved on the node and should be an administrator decision."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-core-spec.lua"
download: /assets/slurm-lua/block-core-spec.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block --core-spec and --thread-spec", "slurm cpu, task and node counts", "block core spec"]
related:
  - { slug: require-whole-node-cpu-multiples, title: "Require whole-node CPU counts on exclusive partitions" }
  - { slug: cap-task-count, title: "Cap the number of tasks per job" }
  - { slug: warn-one-task-many-nodes, title: "Warn about multi-node jobs with a single task" }
  - { slug: cap-mincpus-per-node, title: "Cap --mincpus at the node core count" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-core-spec.lua](/assets/slurm-lua/block-core-spec.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-core-spec.lua
  Block --core-spec and --thread-spec

  Refuse user requests for specialized cores or threads. Those options
  change how system cores are reserved on the node and should be an
  administrator decision.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-core-spec/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.core_spec ~= slurm.NO_VAL16 or job_desc.thread_spec ~= slurm.NO_VAL16 then
    return reject("--core-spec and --thread-spec are not available to users.")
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
| core_spec = 2 | rejected (slurm.ERROR) |
| thread_spec = 2 | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
