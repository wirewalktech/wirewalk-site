---
layout: script
title: "Route jobs to a partition by node count"
seo_title: "Route jobs to a partition by node count - Slurm job_submit.lua"
description: "Send wide jobs to the partition built for them and everything else to the general partition, when the submission names no partition."
summary: "Send wide jobs to the partition built for them and everything else to the general partition, when the submission names no partition."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-by-node-count.lua"
download: /assets/slurm-lua/route-by-node-count.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua route jobs to a partition by node count", "slurm partition routing", "route by node count"]
related:
  - { slug: reject-unknown-partition, title: "Reject unknown or inaccessible partition names" }
  - { slug: add-overflow-partition, title: "Add an overflow partition to every request" }
  - { slug: reject-multi-partition, title: "Reject jobs that list several partitions" }
  - { slug: cap-partition-list-length, title: "Limit how many partitions a job may list" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-by-node-count.lua](/assets/slurm-lua/route-by-node-count.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-by-node-count.lua
  Route jobs to a partition by node count

  Send wide jobs to the partition built for them and everything else to the
  general partition, when the submission names no partition.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-by-node-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WIDE_NODES = 16 -- jobs this wide or wider
local WIDE_PARTITION = "long" -- go here

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  if node_count(job_desc) >= WIDE_NODES then
    job_desc.partition = WIDE_PARTITION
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
| `WIDE_NODES` | `16` | jobs this wide or wider |
| `WIDE_PARTITION` | `"long"` | go here |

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
| min_nodes = 32 | accepted; partition = "long" |
| min_nodes = 4 | accepted; partition left unset |
| min_nodes = 32; partition = "batch" | accepted; partition = "batch" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
