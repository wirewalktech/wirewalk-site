---
layout: script
title: "Raise tiny memory requests to a floor"
seo_title: "Raise tiny memory requests to a floor - Slurm job_submit.lua"
description: "Lift memory requests below a floor up to the floor. Requests of a few megabytes are usually a missing unit suffix and end in an immediate out-of-memory kill."
summary: "Lift memory requests below a floor up to the floor. Requests of a few megabytes are usually a missing unit suffix and end in an immediate out-of-memory kill."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "min-memory-floor.lua"
download: /assets/slurm-lua/min-memory-floor.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua raise tiny memory requests to a floor", "slurm memory requests", "min memory floor"]
related:
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
  - { slug: warn-mem-near-node-size, title: "Warn when --mem is close to a whole node" }
  - { slug: cap-memory-by-account, title: "Cap per-node memory by charge account" }
  - { slug: reject-mem-over-partition-max, title: "Reject memory above the partition MaxMemPerNode" }
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download min-memory-floor.lua](/assets/slurm-lua/min-memory-floor.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  min-memory-floor.lua
  Raise tiny memory requests to a floor

  Lift memory requests below a floor up to the floor. Requests of a few
  megabytes are usually a missing unit suffix and end in an immediate
  out-of-memory kill.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/min-memory-floor/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FLOOR_MB = 256 -- smallest useful request, in MB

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
  if mem and mem > 0 and mem < FLOOR_MB then
    if per_cpu then job_desc.min_mem_per_cpu = FLOOR_MB else job_desc.min_mem_per_node = FLOOR_MB end
    note("Memory request raised from %d MB to the %d MB minimum. Did you forget a G suffix?", mem, FLOOR_MB)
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
| `FLOOR_MB` | `256` | smallest useful request, in MB |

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
| min_mem_per_node = 16 | accepted; min_mem_per_node = 256 |
| min_mem_per_cpu = 4 | accepted; min_mem_per_cpu = 256 |
| min_mem_per_node = 0 | accepted; min_mem_per_node = 0 |
| min_mem_per_node = 1024 | accepted; min_mem_per_node = 1024 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
