---
layout: script
title: "Raise CPUs per task to cover a large --mem-per-cpu"
seo_title: "Raise CPUs per task to cover a large --mem-per-cpu"
description: "When memory per CPU is above a core's share, raise cpus-per-task so the job is charged for the cores whose memory it takes, and lower memory per CPU to..."
summary: "When memory per CPU is above a core's share, raise cpus-per-task so the job is charged for the cores whose memory it takes, and lower memory per CPU to match. The total memory stays the same."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "convert-mem-per-cpu-to-cpus.lua"
download: /assets/slurm-lua/convert-mem-per-cpu-to-cpus.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua raise cpus per task to cover a large --mem-per-cpu", "slurm memory requests", "convert mem per cpu to cpus"]
related:
  - { slug: reject-mem-zero, title: "Reject --mem=0 on shared partitions" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
  - { slug: warn-mem-near-node-size, title: "Warn when --mem is close to a whole node" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download convert-mem-per-cpu-to-cpus.lua](/assets/slurm-lua/convert-mem-per-cpu-to-cpus.lua){: .download-link} 57 lines, Lua 5.1 to 5.4.

```lua
--[[
  convert-mem-per-cpu-to-cpus.lua
  Raise CPUs per task to cover a large --mem-per-cpu

  When memory per CPU is above a core's share, raise cpus-per-task so the
  job is charged for the cores whose memory it takes, and lower memory per
  CPU to match. The total memory stays the same.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/convert-mem-per-cpu-to-cpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MB_PER_CORE = 4000 -- node memory divided by cores, in MB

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
  if not (mem and per_cpu) or mem <= MB_PER_CORE then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  local factor = math.ceil(mem / MB_PER_CORE)
  job_desc.cpus_per_task = cpt * factor
  job_desc.min_mem_per_cpu = math.ceil(mem / factor)
  note("Memory per CPU is above %d MB; CPUs per task raised from %d to %d.", MB_PER_CORE, cpt, cpt * factor)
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
| `MB_PER_CORE` | `4000` | node memory divided by cores, in MB |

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
| min_mem_per_cpu = 16000 | accepted; cpus_per_task = 4; min_mem_per_cpu = 4000 |
| min_mem_per_cpu = 10000; cpus_per_task = 2 | accepted; cpus_per_task = 6; min_mem_per_cpu = 3334 |
| min_mem_per_cpu = 4000 | accepted; cpus_per_task left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Slurm's MaxMemPerCPU does a similar adjustment itself. Use one or the other, not both.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
