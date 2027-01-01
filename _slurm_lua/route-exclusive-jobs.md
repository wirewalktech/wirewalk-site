---
layout: script
title: "Route --exclusive jobs to the whole-node partition"
seo_title: "Route --exclusive jobs to the whole-node partition"
description: "Move jobs that ask for --exclusive and name no partition to the partition that allocates whole nodes, instead of letting them empty out shared nodes."
summary: "Move jobs that ask for --exclusive and name no partition to the partition that allocates whole nodes, instead of letting them empty out shared nodes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-exclusive-jobs.lua"
download: /assets/slurm-lua/route-exclusive-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua route --exclusive jobs to the whole-node partition", "slurm partition routing", "route exclusive jobs"]
related:
  - { slug: pick-partition-by-walltime-fit, title: "Pick the first partition whose MaxTime fits the job" }
  - { slug: require-explicit-partition, title: "Require every job to name a partition" }
  - { slug: add-scavenger-partition, title: "Add a preemptible partition to requeueable jobs" }
  - { slug: normalize-partition-case, title: "Lowercase partition names in submissions" }
  - { slug: require-whole-node-cpu-multiples, title: "Require whole-node CPU counts on exclusive partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-exclusive-jobs.lua](/assets/slurm-lua/route-exclusive-jobs.lua){: .download-link} 36 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-exclusive-jobs.lua
  Route --exclusive jobs to the whole-node partition

  Move jobs that ask for --exclusive and name no partition to the partition
  that allocates whole nodes, instead of letting them empty out shared
  nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-exclusive-jobs/
  Wirewalk Advisory. Provided as is, without warranty.
]]


-- Settings. Edit these for your site.
local WHOLE_NODE_PARTITION = "long"

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition == nil and job_desc.shared == slurm.JOB_SHARED_NONE then
    job_desc.partition = WHOLE_NODE_PARTITION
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
| `WHOLE_NODE_PARTITION` | `"long"` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| shared = 0 | accepted; partition = "long" |
| a request with nothing set | accepted; partition left unset |
| shared = 0; partition = "gpu" | accepted; partition = "gpu" |

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
