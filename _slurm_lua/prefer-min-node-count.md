---
layout: script
title: "Pack jobs onto the fewest nodes"
seo_title: "Pack jobs onto the fewest nodes - Slurm job_submit.lua"
description: "Set the --use-min-nodes flag on every job so that a request with a node range is placed on the smallest node count that satisfies it, leaving whole nodes..."
summary: "Set the --use-min-nodes flag on every job so that a request with a node range is placed on the smallest node count that satisfies it, leaving whole nodes free for larger work."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "prefer-min-node-count.lua"
download: /assets/slurm-lua/prefer-min-node-count.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua pack jobs onto the fewest nodes", "slurm cpu, task and node counts", "prefer min node count"]
related:
  - { slug: block-spread-job, title: "Remove --spread-job from submissions" }
  - { slug: reject-small-jobs-in-large-partition, title: "Keep small jobs out of the large-job partition" }
  - { slug: strip-socket-core-constraints, title: "Remove socket and core layout constraints" }
  - { slug: reject-contiguous, title: "Reject --contiguous node requests" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download prefer-min-node-count.lua](/assets/slurm-lua/prefer-min-node-count.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  prefer-min-node-count.lua
  Pack jobs onto the fewest nodes

  Set the --use-min-nodes flag on every job so that a request with a node
  range is placed on the smallest node count that satisfies it, leaving
  whole nodes free for larger work.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prefer-min-node-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function set_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value end
  return value + bit
end

local function check(job_desc, part_list, uid, job_rec)
  job_desc.bitflags = set_bit(job_desc.bitflags, slurm.USE_MIN_NODES)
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
| a request with nothing set | accepted; bitflags = 512 |
| bitflags = 512 | accepted; bitflags = 512 |
| bitflags = 256 | accepted; bitflags = 768 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
