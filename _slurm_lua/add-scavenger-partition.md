---
layout: script
title: "Add a preemptible partition to requeueable jobs"
seo_title: "Add a preemptible partition to requeueable jobs"
description: "Append the preemptible scavenger partition to jobs that allow requeue, so they can start early on idle owner nodes."
summary: "Append the preemptible scavenger partition to jobs that allow requeue, so they can start early on idle owner nodes. Jobs that cannot be requeued are left alone."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "add-scavenger-partition.lua"
download: /assets/slurm-lua/add-scavenger-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add a preemptible partition to requeueable jobs", "slurm partition routing", "add scavenger partition"]
related:
  - { slug: normalize-partition-case, title: "Lowercase partition names in submissions" }
  - { slug: route-by-qos, title: "Choose the partition from the requested QOS" }
  - { slug: block-account-in-partition, title: "Block certain accounts from certain partitions" }
  - { slug: route-by-time-limit, title: "Route jobs to a partition by time limit" }
  - { slug: preemptible-qos-requires-requeue, title: "Make jobs in the preemptible QOS requeueable" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download add-scavenger-partition.lua](/assets/slurm-lua/add-scavenger-partition.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  add-scavenger-partition.lua
  Add a preemptible partition to requeueable jobs

  Append the preemptible scavenger partition to jobs that allow requeue, so
  they can start early on idle owner nodes. Jobs that cannot be requeued are
  left alone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/add-scavenger-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCAVENGER = "long" -- preemptible partition name

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  local names = partitions_of(job_desc)
  if #names ~= 1 or job_desc.requeue ~= 1 then return slurm.SUCCESS end
  if names[1] ~= SCAVENGER then
    job_desc.partition = names[1] .. "," .. SCAVENGER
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
| `SCAVENGER` | `"long"` | preemptible partition name |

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
| partition = "batch"; requeue = 1 | accepted; partition = "batch,long" |
| partition = "batch" | accepted; partition = "batch" |
| partition = "long"; requeue = 1 | accepted; partition = "long" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
