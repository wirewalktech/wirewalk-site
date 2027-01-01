---
layout: script
title: "Round CPUs per task up to whole cores"
seo_title: "Round CPUs per task up to whole cores - Slurm job_submit.lua"
description: "On hyperthreaded nodes, round an odd --cpus-per-task up to the next even number so a task never shares a physical core with another job's thread."
summary: "On hyperthreaded nodes, round an odd --cpus-per-task up to the next even number so a task never shares a physical core with another job's thread."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "round-cpus-to-whole-cores.lua"
download: /assets/slurm-lua/round-cpus-to-whole-cores.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua round cpus per task up to whole cores", "slurm cpu, task and node counts", "round cpus to whole cores"]
related:
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
  - { slug: prefer-min-node-count, title: "Pack jobs onto the fewest nodes" }
  - { slug: block-spread-job, title: "Remove --spread-job from submissions" }
  - { slug: reject-small-jobs-in-large-partition, title: "Keep small jobs out of the large-job partition" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download round-cpus-to-whole-cores.lua](/assets/slurm-lua/round-cpus-to-whole-cores.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  round-cpus-to-whole-cores.lua
  Round CPUs per task up to whole cores

  On hyperthreaded nodes, round an odd --cpus-per-task up to the next even
  number so a task never shares a physical core with another job's thread.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/round-cpus-to-whole-cores/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local THREADS_PER_CORE = 2 -- hardware threads per core on your nodes

local function check(job_desc, part_list, uid, job_rec)
  local cpt = job_desc.cpus_per_task
  if cpt ~= slurm.NO_VAL16 and cpt > 1 and cpt % THREADS_PER_CORE ~= 0 then
    job_desc.cpus_per_task = cpt + THREADS_PER_CORE - (cpt % THREADS_PER_CORE)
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
| `THREADS_PER_CORE` | `2` | hardware threads per core on your nodes |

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
| cpus_per_task = 3 | accepted; cpus_per_task = 4 |
| cpus_per_task = 4 | accepted; cpus_per_task = 4 |
| cpus_per_task = 1 | accepted; cpus_per_task = 1 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
