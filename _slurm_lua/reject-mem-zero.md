---
layout: script
title: "Reject --mem=0 on shared partitions"
seo_title: "Reject --mem=0 on shared partitions - Slurm job_submit.lua"
description: "Refuse --mem=0, which asks for all memory on every allocated node. On partitions where nodes are shared it turns a one-core job into a whole-node job..."
summary: "Refuse --mem=0, which asks for all memory on every allocated node. On partitions where nodes are shared it turns a one-core job into a whole-node job without saying so."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-mem-zero.lua"
download: /assets/slurm-lua/reject-mem-zero.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject --mem=0 on shared partitions", "slurm memory requests", "reject mem zero"]
related:
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
  - { slug: warn-mem-near-node-size, title: "Warn when --mem is close to a whole node" }
  - { slug: cap-memory-by-account, title: "Cap per-node memory by charge account" }
  - { slug: block-exclusive-on-gpu-partition, title: "Reject --exclusive on shared GPU partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-mem-zero.lua](/assets/slurm-lua/reject-mem-zero.lua){: .download-link} 67 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-mem-zero.lua
  Reject --mem=0 on shared partitions

  Refuse --mem=0, which asks for all memory on every allocated node. On
  partitions where nodes are shared it turns a one-core job into a
  whole-node job without saying so.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-mem-zero/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WHOLE_NODE_OK = { bigmem = true } -- partitions where --mem=0 is fine

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  if mem == 0 and not per_cpu then
    for _, name in ipairs(partitions_of(job_desc)) do
      if WHOLE_NODE_OK[name] then return slurm.SUCCESS end
    end
    return reject("--mem=0 takes all memory on the node. Ask for the memory you need, or use --exclusive.")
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
| `WHOLE_NODE_OK` | `{ bigmem = true }` | partitions where --mem=0 is fine |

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
| min_mem_per_node = 0 | rejected (slurm.ERROR) |
| min_mem_per_node = 0; partition = "bigmem" | accepted |
| min_mem_per_node = 1 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
