---
layout: script
title: "Warn when --mem is close to a whole node"
seo_title: "Warn when --mem is close to a whole node (job_submit.lua)"
description: "Tell the user when a per-node memory request is within a few percent of total node memory."
summary: "Tell the user when a per-node memory request is within a few percent of total node memory. Such a job can only start on a completely empty node and will wait much longer than expected."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-mem-near-node-size.lua"
download: /assets/slurm-lua/warn-mem-near-node-size.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when --mem is close to a whole node", "slurm memory requests", "warn mem near node size"]
related:
  - { slug: cap-memory-by-account, title: "Cap per-node memory by charge account" }
  - { slug: reject-mem-over-partition-max, title: "Reject memory above the partition MaxMemPerNode" }
  - { slug: require-mem-on-shared-partitions, title: "Require --mem only on shared partitions" }
  - { slug: round-memory-to-gb, title: "Round memory requests up to whole gigabytes" }
  - { slug: require-whole-node-cpu-multiples, title: "Require whole-node CPU counts on exclusive partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-mem-near-node-size.lua](/assets/slurm-lua/warn-mem-near-node-size.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-mem-near-node-size.lua
  Warn when --mem is close to a whole node

  Tell the user when a per-node memory request is within a few percent of
  total node memory. Such a job can only start on a completely empty node
  and will wait much longer than expected.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-mem-near-node-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NODE_MB = 256000 -- RealMemory of a standard node, in MB
local THRESHOLD = 0.9 -- warn at this share of node memory

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Memory request in MB as (amount, per_cpu). Returns nil when no memory
-- was requested.
local function mem_mb(job_desc)
  local per_cpu = job_desc.min_mem_per_cpu
  if per_cpu ~= nil and per_cpu ~= slurm.NO_VAL64 then return per_cpu, true end
  local per_node = job_desc.min_mem_per_node
  if per_node ~= nil and per_node ~= slurm.NO_VAL64 then return per_node, false end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local mem, per_cpu = mem_mb(job_desc)
  if mem and not per_cpu and mem >= NODE_MB * THRESHOLD and mem <= NODE_MB then
    note("--mem=%dM is nearly a whole node (%dM). The job will wait for an empty node; ask for less if you can.",
         mem, NODE_MB)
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
| `NODE_MB` | `256000` | RealMemory of a standard node, in MB |
| `THRESHOLD` | `0.9` | warn at this share of node memory |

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
| min_mem_per_node = 250000 | accepted; message contains "nearly a whole node" |
| min_mem_per_node = 64000 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
