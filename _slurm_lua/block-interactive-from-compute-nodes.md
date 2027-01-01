---
layout: script
title: "Block nested allocations from compute nodes"
seo_title: "Block nested allocations from compute nodes (job_submit.lua)"
description: "Reject interactive allocations requested from a compute node. Nested salloc sessions started inside another job are a common cause of orphaned allocations."
summary: "Reject interactive allocations requested from a compute node. Nested salloc sessions started inside another job are a common cause of orphaned allocations."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-interactive-from-compute-nodes.lua"
download: /assets/slurm-lua/block-interactive-from-compute-nodes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block nested allocations from compute nodes", "slurm interactive jobs", "block interactive from compute nodes"]
related:
  - { slug: cap-interactive-time, title: "Cap the time limit of interactive jobs" }
  - { slug: default-interactive-time, title: "Set a short default time for interactive jobs" }
  - { slug: cap-interactive-cpus, title: "Cap CPUs for interactive jobs" }
  - { slug: cap-interactive-gpus, title: "Limit interactive jobs to one GPU" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-interactive-from-compute-nodes.lua](/assets/slurm-lua/block-interactive-from-compute-nodes.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-interactive-from-compute-nodes.lua
  Block nested allocations from compute nodes

  Reject interactive allocations requested from a compute node. Nested
  salloc sessions started inside another job are a common cause of orphaned
  allocations.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-interactive-from-compute-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local COMPUTE_PATTERN = "^node%d+" -- Lua pattern matching compute node hostnames

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  local host = job_desc.alloc_node
  if not is_batch(job_desc) and host ~= nil and host:match(COMPUTE_PATTERN) then
    return reject("Start interactive sessions from a login node, not from inside another job (%s).", host)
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
| `COMPUTE_PATTERN` | `"^node%d+"` | Lua pattern matching compute node hostnames |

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
| alloc_node = "node017" | rejected (slurm.ERROR) |
| alloc_node = "login01" | accepted |
| alloc_node = "node017"; script = "#!/bin/bash\n" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
