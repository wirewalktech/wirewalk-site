---
layout: script
title: "Cap memory per node on Slurm jobs"
seo_title: "Cap memory per node on Slurm jobs (job_submit.lua)"
description: "Reject --mem requests larger than the biggest node can supply. The job would otherwise be accepted and pend forever, or be rejected with a message that..."
summary: "Reject --mem requests larger than the biggest node can supply. The job would otherwise be accepted and pend forever, or be rejected with a message that does not say which number is wrong."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-mem-per-node.lua"
download: /assets/slurm-lua/cap-mem-per-node.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap memory per node on slurm jobs", "slurm memory requests", "cap mem per node"]
related:
  - { slug: default-mem-per-cpu, title: "Set a default memory per CPU" }
  - { slug: default-mem-by-partition, title: "Set default memory per CPU by partition" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
  - { slug: reject-mem-zero, title: "Reject --mem=0 on shared partitions" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-mem-per-node.lua](/assets/slurm-lua/cap-mem-per-node.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-mem-per-node.lua
  Cap memory per node on Slurm jobs

  Reject --mem requests larger than the biggest node can supply. The job
  would otherwise be accepted and pend forever, or be rejected with a
  message that does not say which number is wrong.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-mem-per-node/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MB_PER_NODE = 1000000 -- largest node RealMemory, in MB

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  if mem and not per_cpu and mem > MAX_MB_PER_NODE then
    return reject("--mem=%dM is more than any node has (%dM).", mem, MAX_MB_PER_NODE)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_MB_PER_NODE` | `1000000` | largest node RealMemory, in MB |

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
| min_mem_per_node = 2000000 | rejected (slurm.ERROR) |
| min_mem_per_node = 512000 | accepted |
| min_mem_per_cpu = 2000000 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
