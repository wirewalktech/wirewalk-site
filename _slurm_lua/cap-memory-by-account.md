---
layout: script
title: "Cap per-node memory by charge account"
seo_title: "Cap per-node memory by charge account - Slurm job_submit.lua"
description: "Apply a lower memory ceiling to selected accounts, such as trial or teaching accounts, while leaving research accounts at the hardware limit."
summary: "Apply a lower memory ceiling to selected accounts, such as trial or teaching accounts, while leaving research accounts at the hardware limit."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-memory-by-account.lua"
download: /assets/slurm-lua/cap-memory-by-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap per-node memory by charge account", "slurm memory requests", "cap memory by account"]
related:
  - { slug: reject-mem-over-partition-max, title: "Reject memory above the partition MaxMemPerNode" }
  - { slug: require-mem-on-shared-partitions, title: "Require --mem only on shared partitions" }
  - { slug: round-memory-to-gb, title: "Round memory requests up to whole gigabytes" }
  - { slug: cap-tmp-disk-request, title: "Cap --tmp local disk requests" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-memory-by-account.lua](/assets/slurm-lua/cap-memory-by-account.lua){: .download-link} 76 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-memory-by-account.lua
  Cap per-node memory by charge account

  Apply a lower memory ceiling to selected accounts, such as trial or
  teaching accounts, while leaving research accounts at the hardware limit.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-memory-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { trial = 16000, teaching = 32000 } -- MB per node, by account

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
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
  if not mem then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  local cap = CAPS[account]
  if not cap then return slurm.SUCCESS end
  local per_node = mem
  if per_cpu then per_node = mem * cpu_count(job_desc) / node_count(job_desc) end
  if per_node > cap then
    return reject("Account %s is limited to %d MB of memory per node.", account, cap)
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
| `CAPS` | `{ trial = 16000, teaching = 32000 }` | MB per node, by account |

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
| account = "trial"; min_mem_per_node = 32000 | rejected (slurm.ERROR) |
| account = "trial"; min_mem_per_node = 8000 | accepted |
| account = "trial"; min_mem_per_cpu = 4000; num_tasks = 8 | rejected (slurm.ERROR) |
| min_mem_per_node = 500000 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
