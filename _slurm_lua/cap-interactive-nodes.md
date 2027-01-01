---
layout: script
title: "Limit interactive jobs to one node"
seo_title: "Limit interactive jobs to one node - Slurm job_submit.lua"
description: "Reject interactive allocations spanning several nodes. Multi-node interactive debugging is a special case that can be granted through a reservation instead."
summary: "Reject interactive allocations spanning several nodes. Multi-node interactive debugging is a special case that can be granted through a reservation instead."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-interactive-nodes.lua"
download: /assets/slurm-lua/cap-interactive-nodes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit interactive jobs to one node", "slurm interactive jobs", "cap interactive nodes"]
related:
  - { slug: interactive-priority-boost, title: "Boost the priority of interactive jobs" }
  - { slug: block-interactive-exclusive, title: "Reject --exclusive on interactive jobs" }
  - { slug: require-interactive-time, title: "Require a time limit on interactive jobs" }
  - { slug: cap-interactive-memory, title: "Cap memory for interactive jobs" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-interactive-nodes.lua](/assets/slurm-lua/cap-interactive-nodes.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-interactive-nodes.lua
  Limit interactive jobs to one node

  Reject interactive allocations spanning several nodes. Multi-node
  interactive debugging is a special case that can be granted through a
  reservation instead.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-interactive-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_NODES = 1

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) and node_count(job_desc) > MAX_NODES then
    return reject("Interactive sessions are limited to %d node(s).", MAX_NODES)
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
| `MAX_NODES` | `1` |  |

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
| min_nodes = 4 | rejected (slurm.ERROR) |
| min_nodes = 1 | accepted |
| min_nodes = 4; script = "#!/bin/bash\n" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
