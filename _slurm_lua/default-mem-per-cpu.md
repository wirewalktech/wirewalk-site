---
layout: script
title: "Set a default memory per CPU"
seo_title: "Set a default memory per CPU - Slurm job_submit.lua"
description: "Give jobs with no memory request a per-CPU default and tell the user. The same effect as DefMemPerCPU, but the user sees the number at submit time instead..."
summary: "Give jobs with no memory request a per-CPU default and tell the user. The same effect as DefMemPerCPU, but the user sees the number at submit time instead of discovering it after an OOM kill."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-mem-per-cpu.lua"
download: /assets/slurm-lua/default-mem-per-cpu.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set a default memory per cpu", "slurm memory requests", "default mem per cpu"]
related:
  - { slug: default-mem-by-partition, title: "Set default memory per CPU by partition" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
  - { slug: reject-mem-zero, title: "Reject --mem=0 on shared partitions" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
  - { slug: default-mem-per-gpu, title: "Set default memory per GPU" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-mem-per-cpu.lua](/assets/slurm-lua/default-mem-per-cpu.lua){: .download-link} 53 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-mem-per-cpu.lua
  Set a default memory per CPU

  Give jobs with no memory request a per-CPU default and tell the user. The
  same effect as DefMemPerCPU, but the user sees the number at submit time
  instead of discovering it after an OOM kill.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-mem-per-cpu/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULT_MB = 2000 -- MB per CPU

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
  if mem_mb(job_desc) == nil and job_desc.mem_per_tres == nil then
    job_desc.min_mem_per_cpu = DEFAULT_MB
    note("No memory requested; using %d MB per CPU.", DEFAULT_MB)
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
| `DEFAULT_MB` | `2000` | MB per CPU |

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
| a request with nothing set | accepted; min_mem_per_cpu = 2000 |
| min_mem_per_node = 100 | accepted; min_mem_per_cpu left unset |
| mem_per_tres = "gres/gpu:100" | accepted; min_mem_per_cpu left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
