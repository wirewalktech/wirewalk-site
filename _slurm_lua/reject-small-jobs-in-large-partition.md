---
layout: script
title: "Keep small jobs out of the large-job partition"
seo_title: "Keep small jobs out of the large-job partition"
description: "Reject jobs below a minimum node count in a partition reserved for large runs, so that partition is not filled node by node with serial work."
summary: "Reject jobs below a minimum node count in a partition reserved for large runs, so that partition is not filled node by node with serial work."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-small-jobs-in-large-partition.lua"
download: /assets/slurm-lua/reject-small-jobs-in-large-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua keep small jobs out of the large-job partition", "slurm cpu, task and node counts", "reject small jobs in large partition"]
related:
  - { slug: strip-socket-core-constraints, title: "Remove socket and core layout constraints" }
  - { slug: reject-contiguous, title: "Reject --contiguous node requests" }
  - { slug: block-core-spec, title: "Block --core-spec and --thread-spec" }
  - { slug: require-whole-node-cpu-multiples, title: "Require whole-node CPU counts on exclusive partitions" }
  - { slug: debug-partition-guard, title: "Keep the debug partition for small test jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-small-jobs-in-large-partition.lua](/assets/slurm-lua/reject-small-jobs-in-large-partition.lua){: .download-link} 62 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-small-jobs-in-large-partition.lua
  Keep small jobs out of the large-job partition

  Reject jobs below a minimum node count in a partition reserved for large
  runs, so that partition is not filled node by node with serial work.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-small-jobs-in-large-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_NODES = { long = 4 } -- smallest job accepted, by partition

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
  for _, name in ipairs(partitions_of(job_desc)) do
    local least = MIN_NODES[name]
    if least and node_count(job_desc) < least then
      return reject("Partition %s is for jobs of %d nodes or more.", name, least)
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
| `MIN_NODES` | `{ long = 4 }` | smallest job accepted, by partition |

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
| partition = "long"; min_nodes = 2 | rejected (slurm.ERROR) |
| partition = "long"; min_nodes = 4 | accepted |
| partition = "batch" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
