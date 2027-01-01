---
layout: script
title: "Keep multi-node jobs out of serial partitions"
seo_title: "Keep multi-node jobs out of serial partitions (job_submit.lua)"
description: "Reject jobs asking for more than one node in partitions meant for single-node work, with a message that names the partition to use instead."
summary: "Reject jobs asking for more than one node in partitions meant for single-node work, with a message that names the partition to use instead."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "single-node-partition-guard.lua"
download: /assets/slurm-lua/single-node-partition-guard.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua keep multi-node jobs out of serial partitions", "slurm cpu, task and node counts", "single node partition guard"]
related:
  - { slug: require-tasks-on-multi-node-jobs, title: "Require a task count on multi-node jobs" }
  - { slug: cap-ntasks-per-node, title: "Cap --ntasks-per-node at the node core count" }
  - { slug: round-cpus-to-whole-cores, title: "Round CPUs per task up to whole cores" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download single-node-partition-guard.lua](/assets/slurm-lua/single-node-partition-guard.lua){: .download-link} 63 lines, Lua 5.1 to 5.4.

```lua
--[[
  single-node-partition-guard.lua
  Keep multi-node jobs out of serial partitions

  Reject jobs asking for more than one node in partitions meant for
  single-node work, with a message that names the partition to use instead.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/single-node-partition-guard/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SERIAL = { debug = true, bigmem = true } -- single-node partitions
local MULTI_NODE_PARTITION = "batch" -- where to send people

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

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
  if node_count(job_desc) <= 1 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if SERIAL[name] then
      return reject("Partition %s is for single-node jobs. Use %s for multi-node work.", name, MULTI_NODE_PARTITION)
    end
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
| `SERIAL` | `{ debug = true, bigmem = true }` | single-node partitions |
| `MULTI_NODE_PARTITION` | `"batch"` | where to send people |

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
| partition = "bigmem"; min_nodes = 2 | rejected (slurm.ERROR) |
| partition = "bigmem"; min_nodes = 1 | accepted |
| partition = "batch"; min_nodes = 8 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
