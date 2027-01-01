---
layout: script
title: "Block batch jobs in the interactive partition"
seo_title: "Block batch jobs in the interactive partition (job_submit.lua)"
description: "Reject sbatch submissions to the interactive partition so it is not filled with batch work that makes people wait for a shell."
summary: "Reject sbatch submissions to the interactive partition so it is not filled with batch work that makes people wait for a shell."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-batch-in-interactive-partition.lua"
download: /assets/slurm-lua/block-batch-in-interactive-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block batch jobs in the interactive partition", "slurm interactive jobs", "block batch in interactive partition"]
related:
  - { slug: interactive-qos, title: "Put interactive jobs under an interactive QOS" }
  - { slug: cap-interactive-nodes, title: "Limit interactive jobs to one node" }
  - { slug: interactive-priority-boost, title: "Boost the priority of interactive jobs" }
  - { slug: block-interactive-exclusive, title: "Reject --exclusive on interactive jobs" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-batch-in-interactive-partition.lua](/assets/slurm-lua/block-batch-in-interactive-partition.lua){: .download-link} 56 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-batch-in-interactive-partition.lua
  Block batch jobs in the interactive partition

  Reject sbatch submissions to the interactive partition so it is not filled
  with batch work that makes people wait for a shell.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-batch-in-interactive-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local INTERACTIVE_PARTITION = "debug"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

-- True when the request names the given partition (alone or in a list).
local function in_partition(job_desc, wanted)
  if job_desc.partition == nil then return false end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    if name == wanted then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if is_batch(job_desc) and in_partition(job_desc, INTERACTIVE_PARTITION) then
    return reject("Partition %s is for interactive sessions (salloc, srun). Submit batch jobs elsewhere.", INTERACTIVE_PARTITION)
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
| `INTERACTIVE_PARTITION` | `"debug"` |  |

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
| partition = "debug"; script = "#!/bin/bash\n" | rejected (slurm.ERROR) |
| partition = "debug" | accepted |
| partition = "batch"; script = "#!/bin/bash\n" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
