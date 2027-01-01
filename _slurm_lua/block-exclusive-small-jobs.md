---
layout: script
title: "Reject --exclusive on small jobs"
seo_title: "Reject --exclusive on small jobs - Slurm job_submit.lua"
description: "Refuse --exclusive for jobs that ask for only a few CPUs. Taking a 64-core node to run a single-core job is the most common source of wasted capacity."
summary: "Refuse --exclusive for jobs that ask for only a few CPUs. Taking a 64-core node to run a single-core job is the most common source of wasted capacity."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-exclusive-small-jobs.lua"
download: /assets/slurm-lua/block-exclusive-small-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject --exclusive on small jobs", "slurm constraints, features and node selection", "block exclusive small jobs"]
related:
  - { slug: block-oversubscribe, title: "Reject --oversubscribe requests" }
  - { slug: default-exclusive-user, title: "Share nodes only between one user's jobs" }
  - { slug: cap-nodelist-length, title: "Cap the size of --nodelist requests" }
  - { slug: lowercase-constraints, title: "Lowercase feature names in --constraint" }
  - { slug: reject-small-jobs-in-large-partition, title: "Keep small jobs out of the large-job partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-exclusive-small-jobs.lua](/assets/slurm-lua/block-exclusive-small-jobs.lua){: .download-link} 61 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-exclusive-small-jobs.lua
  Reject --exclusive on small jobs

  Refuse --exclusive for jobs that ask for only a few CPUs. Taking a 64-core
  node to run a single-core job is the most common source of wasted
  capacity.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-exclusive-small-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_CPUS = 32 -- about half a node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.shared == slurm.JOB_SHARED_NONE and node_count(job_desc) == 1 and cpu_count(job_desc) < MIN_CPUS then
    return reject("--exclusive with %d CPU(s) would waste most of a node. Ask for at least %d CPUs or drop --exclusive.",
                  cpu_count(job_desc), MIN_CPUS)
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
| `MIN_CPUS` | `32` | about half a node |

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
| shared = 0 | rejected (slurm.ERROR) |
| shared = 0; num_tasks = 48 | accepted |
| shared = 0; min_nodes = 4 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
