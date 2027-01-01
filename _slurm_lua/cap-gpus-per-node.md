---
layout: script
title: "Cap GPUs requested per node"
seo_title: "Cap GPUs requested per node - Slurm job_submit.lua"
description: "Reject --gpus-per-node or --gres=gpu values above the number of GPUs in one node. No node could satisfy the request, and the job would pend indefinitely."
summary: "Reject --gpus-per-node or --gres=gpu values above the number of GPUs in one node. No node could satisfy the request, and the job would pend indefinitely."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-gpus-per-node.lua"
download: /assets/slurm-lua/cap-gpus-per-node.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap gpus requested per node", "slurm gpu requests", "cap gpus per node"]
related:
  - { slug: cap-gpus-per-job, title: "Cap total GPUs per Slurm job" }
  - { slug: default-cpus-per-gpu, title: "Set default CPUs per GPU" }
  - { slug: cap-cpus-per-gpu, title: "Cap CPUs per GPU on GPU jobs" }
  - { slug: default-mem-per-gpu, title: "Set default memory per GPU" }
  - { slug: cap-node-hours, title: "Cap node-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-gpus-per-node.lua](/assets/slurm-lua/cap-gpus-per-node.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-gpus-per-node.lua
  Cap GPUs requested per node

  Reject --gpus-per-node or --gres=gpu values above the number of GPUs in
  one node. No node could satisfy the request, and the job would pend
  indefinitely.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpus-per-node/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GPUS_PER_NODE = 8 -- GPUs in the largest GPU node

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local per_node = 0
  for item in string.gmatch(job_desc.tres_per_node or "", "[^,]+") do
    if item:match("^gres/gpu") then per_node = per_node + (tonumber(item:match(":(%d+)$")) or 1) end
  end
  if per_node > GPUS_PER_NODE then
    return reject("%d GPUs per node requested; nodes have %d.", per_node, GPUS_PER_NODE)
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
| `GPUS_PER_NODE` | `8` | GPUs in the largest GPU node |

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
| tres_per_node = "gres/gpu:16" | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:a100:8" | accepted |
| tres_per_node = "gres/gpu:a100:4,gres/gpu:t4:6" | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
