---
layout: script
title: "Default jobs to one thread per core"
seo_title: "Default jobs to one thread per core - Slurm job_submit.lua"
description: "Set threads-per-core to 1 when the user did not choose, so each task gets a physical core."
summary: "Set threads-per-core to 1 when the user did not choose, so each task gets a physical core. Users who want both hardware threads can still pass --threads-per-core=2."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-no-hyperthreads.lua"
download: /assets/slurm-lua/default-no-hyperthreads.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua default jobs to one thread per core", "slurm cpu, task and node counts", "default no hyperthreads"]
related:
  - { slug: require-fixed-node-count, title: "Reject node ranges such as -N 2-8" }
  - { slug: reject-fewer-tasks-than-nodes, title: "Reject jobs with fewer tasks than nodes" }
  - { slug: single-node-partition-guard, title: "Keep multi-node jobs out of serial partitions" }
  - { slug: require-tasks-on-multi-node-jobs, title: "Require a task count on multi-node jobs" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-no-hyperthreads.lua](/assets/slurm-lua/default-no-hyperthreads.lua){: .download-link} 34 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-no-hyperthreads.lua
  Default jobs to one thread per core

  Set threads-per-core to 1 when the user did not choose, so each task gets
  a physical core. Users who want both hardware threads can still pass
  --threads-per-core=2.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-no-hyperthreads/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.threads_per_core == slurm.NO_VAL16 then
    job_desc.threads_per_core = 1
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
| a request with nothing set | accepted; threads_per_core = 1 |
| threads_per_core = 2 | accepted; threads_per_core = 2 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Only changes placement on nodes defined with ThreadsPerCore=2 and a cons_tres core-level select type.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
