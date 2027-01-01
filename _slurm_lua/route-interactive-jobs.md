---
layout: script
title: "Route interactive jobs to an interactive partition"
seo_title: "Route interactive jobs to an interactive partition"
description: "Send salloc and srun sessions to the partition set aside for them when the user named none, so they start quickly and stay off production nodes."
summary: "Send salloc and srun sessions to the partition set aside for them when the user named none, so they start quickly and stay off production nodes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-interactive-jobs.lua"
download: /assets/slurm-lua/route-interactive-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua route interactive jobs to an interactive partition", "slurm interactive jobs", "route interactive jobs"]
related:
  - { slug: block-interactive-in-batch-partitions, title: "Block interactive jobs in batch-only partitions" }
  - { slug: block-batch-in-interactive-partition, title: "Block batch jobs in the interactive partition" }
  - { slug: interactive-qos, title: "Put interactive jobs under an interactive QOS" }
  - { slug: cap-interactive-nodes, title: "Limit interactive jobs to one node" }
  - { slug: route-gpu-type-to-partition, title: "Route GPU jobs to a partition by GPU model" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-interactive-jobs.lua](/assets/slurm-lua/route-interactive-jobs.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-interactive-jobs.lua
  Route interactive jobs to an interactive partition

  Send salloc and srun sessions to the partition set aside for them when the
  user named none, so they start quickly and stay off production nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-interactive-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local INTERACTIVE_PARTITION = "debug"

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) and job_desc.partition == nil then
    job_desc.partition = INTERACTIVE_PARTITION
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
| a request with nothing set | accepted; partition = "debug" |
| script = "#!/bin/bash\n" | accepted; partition left unset |
| partition = "gpu" | accepted; partition = "gpu" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
