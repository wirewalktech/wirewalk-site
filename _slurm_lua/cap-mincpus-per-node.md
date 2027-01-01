---
layout: script
title: "Cap --mincpus at the node core count"
seo_title: "Cap --mincpus at the node core count - Slurm job_submit.lua"
description: "Reject --mincpus values that no node can satisfy. The option filters nodes by CPU count, so a value above the largest node leaves nothing eligible."
summary: "Reject --mincpus values that no node can satisfy. The option filters nodes by CPU count, so a value above the largest node leaves nothing eligible."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-mincpus-per-node.lua"
download: /assets/slurm-lua/cap-mincpus-per-node.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap --mincpus at the node core count", "slurm cpu, task and node counts", "cap mincpus per node"]
related:
  - { slug: cap-cpus-per-task-by-partition, title: "Cap CPUs per task by partition" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
  - { slug: cap-total-cpus, title: "Cap total CPUs per Slurm job" }
  - { slug: cap-node-count, title: "Cap the number of nodes per Slurm job" }
  - { slug: route-by-node-count, title: "Route jobs to a partition by node count" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-mincpus-per-node.lua](/assets/slurm-lua/cap-mincpus-per-node.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-mincpus-per-node.lua
  Cap --mincpus at the node core count

  Reject --mincpus values that no node can satisfy. The option filters nodes
  by CPU count, so a value above the largest node leaves nothing eligible.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-mincpus-per-node/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CORES = 128 -- CPUs on the largest node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.pn_min_cpus
  if want ~= slurm.NO_VAL16 and want > MAX_CORES then
    return reject("--mincpus=%d but the largest node has %d CPUs.", want, MAX_CORES)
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
| `MAX_CORES` | `128` | CPUs on the largest node |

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
| pn_min_cpus = 512 | rejected (slurm.ERROR) |
| pn_min_cpus = 64 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
