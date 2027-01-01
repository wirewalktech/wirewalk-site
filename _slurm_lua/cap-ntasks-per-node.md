---
layout: script
title: "Cap --ntasks-per-node at the node core count"
seo_title: "Cap --ntasks-per-node at the node core count (job_submit.lua)"
description: "Reject --ntasks-per-node above the core count of a node, taking CPUs per task into account, before the scheduler has to work out that no node fits."
summary: "Reject --ntasks-per-node above the core count of a node, taking CPUs per task into account, before the scheduler has to work out that no node fits."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-ntasks-per-node.lua"
download: /assets/slurm-lua/cap-ntasks-per-node.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap --ntasks-per-node at the node core count", "slurm cpu, task and node counts", "cap ntasks per node"]
related:
  - { slug: round-cpus-to-whole-cores, title: "Round CPUs per task up to whole cores" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
  - { slug: prefer-min-node-count, title: "Pack jobs onto the fewest nodes" }
  - { slug: block-spread-job, title: "Remove --spread-job from submissions" }
  - { slug: route-by-node-count, title: "Route jobs to a partition by node count" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-ntasks-per-node.lua](/assets/slurm-lua/cap-ntasks-per-node.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-ntasks-per-node.lua
  Cap --ntasks-per-node at the node core count

  Reject --ntasks-per-node above the core count of a node, taking CPUs per
  task into account, before the scheduler has to work out that no node fits.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-ntasks-per-node/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CORES_PER_NODE = 64 -- cores on a standard node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tpn = job_desc.ntasks_per_node
  if tpn == slurm.NO_VAL16 then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if tpn * cpt > CORES_PER_NODE then
    return reject("%d tasks per node x %d CPUs per task needs %d cores; nodes have %d.", tpn, cpt, tpn * cpt, CORES_PER_NODE)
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
| `CORES_PER_NODE` | `64` | cores on a standard node |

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
| ntasks_per_node = 128 | rejected (slurm.ERROR) |
| ntasks_per_node = 32; cpus_per_task = 4 | rejected (slurm.ERROR) |
| ntasks_per_node = 32; cpus_per_task = 2 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
