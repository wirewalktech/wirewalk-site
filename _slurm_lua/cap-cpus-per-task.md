---
layout: script
title: "Cap CPUs per task at the node core count"
seo_title: "Cap CPUs per task at the node core count (job_submit.lua)"
description: "Reject --cpus-per-task values larger than the cores on the biggest node. A single task cannot span nodes, so such a job can never start and would pend..."
summary: "Reject --cpus-per-task values larger than the cores on the biggest node. A single task cannot span nodes, so such a job can never start and would pend forever."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-cpus-per-task.lua"
download: /assets/slurm-lua/cap-cpus-per-task.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap cpus per task at the node core count", "slurm cpu, task and node counts", "cap cpus per task"]
related:
  - { slug: cap-total-cpus, title: "Cap total CPUs per Slurm job" }
  - { slug: cap-node-count, title: "Cap the number of nodes per Slurm job" }
  - { slug: default-no-hyperthreads, title: "Default jobs to one thread per core" }
  - { slug: require-fixed-node-count, title: "Reject node ranges such as -N 2-8" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-cpus-per-task.lua](/assets/slurm-lua/cap-cpus-per-task.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-cpus-per-task.lua
  Cap CPUs per task at the node core count

  Reject --cpus-per-task values larger than the cores on the biggest node. A
  single task cannot span nodes, so such a job can never start and would
  pend forever.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-cpus-per-task/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CORES = 128 -- cores on the largest node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local cpt = job_desc.cpus_per_task
  if cpt ~= slurm.NO_VAL16 and cpt > MAX_CORES then
    return reject("--cpus-per-task=%d is more than the %d cores on one node. A task cannot span nodes.", cpt, MAX_CORES)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_CORES` | `128` | cores on the largest node |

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
| cpus_per_task = 256 | rejected (slurm.ERROR) |
| cpus_per_task = 128 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
