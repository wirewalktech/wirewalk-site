---
layout: script
title: "Require --mem only on shared partitions"
seo_title: "Require --mem only on shared partitions - Slurm job_submit.lua"
description: "Insist on a memory request for partitions where nodes are shared, and skip the check on whole-node partitions where memory is implied by the node."
summary: "Insist on a memory request for partitions where nodes are shared, and skip the check on whole-node partitions where memory is implied by the node."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-mem-on-shared-partitions.lua"
download: /assets/slurm-lua/require-mem-on-shared-partitions.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require --mem only on shared partitions", "slurm memory requests", "require mem on shared partitions"]
related:
  - { slug: round-memory-to-gb, title: "Round memory requests up to whole gigabytes" }
  - { slug: cap-tmp-disk-request, title: "Cap --tmp local disk requests" }
  - { slug: default-tmp-disk, title: "Set a default --tmp local disk request" }
  - { slug: reject-mem-per-cpu-on-gpu-partition, title: "Require --mem-per-gpu or --mem on GPU partitions" }
  - { slug: block-exclusive-on-gpu-partition, title: "Reject --exclusive on shared GPU partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-mem-on-shared-partitions.lua](/assets/slurm-lua/require-mem-on-shared-partitions.lua){: .download-link} 62 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-mem-on-shared-partitions.lua
  Require --mem only on shared partitions

  Insist on a memory request for partitions where nodes are shared, and skip
  the check on whole-node partitions where memory is implied by the node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-mem-on-shared-partitions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHARED = { batch = true, gpu = true, debug = true } -- partitions that share nodes

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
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
  if mem_mb(job_desc) ~= nil or job_desc.mem_per_tres ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and SHARED[name] then
    return reject("Partition %s shares nodes between jobs. Add --mem or --mem-per-cpu.", name)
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
| `SHARED` | `{ batch = true, gpu = true, debug = true }` | partitions that share nodes |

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
| a request with nothing set | rejected (slurm.ERROR) |
| partition = "long" | accepted |
| partition = "gpu"; min_mem_per_cpu = 1000 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
