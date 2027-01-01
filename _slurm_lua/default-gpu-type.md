---
layout: script
title: "Add a default GPU model to untyped requests"
seo_title: "Add a default GPU model to untyped requests (job_submit.lua)"
description: "Rewrite an untyped per-node GPU request to name the cluster's general-purpose model, keeping the scarce high-end GPUs for jobs that ask for them by name."
summary: "Rewrite an untyped per-node GPU request to name the cluster's general-purpose model, keeping the scarce high-end GPUs for jobs that ask for them by name."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-gpu-type.lua"
download: /assets/slurm-lua/default-gpu-type.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add a default gpu model to untyped requests", "slurm gpu requests", "default gpu type"]
related:
  - { slug: enforce-gres-binding, title: "Turn on --gres-flags=enforce-binding for GPU jobs" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
  - { slug: require-time-limit-gpu, title: "Require a time limit on GPU jobs" }
  - { slug: block-exclusive-on-gpu-partition, title: "Reject --exclusive on shared GPU partitions" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-gpu-type.lua](/assets/slurm-lua/default-gpu-type.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-gpu-type.lua
  Add a default GPU model to untyped requests

  Rewrite an untyped per-node GPU request to name the cluster's
  general-purpose model, keeping the scarce high-end GPUs for jobs that ask
  for them by name.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-gpu-type/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULT_TYPE = "t4" -- model given to requests that name none

local function check(job_desc, part_list, uid, job_rec)
  local tres = job_desc.tres_per_node
  if tres == nil then return slurm.SUCCESS end
  local rewritten, count = tres:gsub("gres/gpu:(%d+)", "gres/gpu:" .. DEFAULT_TYPE .. ":%1")
  if count == 0 and (tres == "gres/gpu" or tres:match("gres/gpu,") or tres:match("gres/gpu$")) then
    rewritten, count = tres:gsub("gres/gpu([,]?)", "gres/gpu:" .. DEFAULT_TYPE .. ":1%1", 1)
  end
  if count > 0 then job_desc.tres_per_node = rewritten end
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
| `DEFAULT_TYPE` | `"t4"` | model given to requests that name none |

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
| tres_per_node = "gres/gpu:2" | accepted; tres_per_node = "gres/gpu:t4:2" |
| tres_per_node = "gres/gpu:a100:2" | accepted; tres_per_node = "gres/gpu:a100:2" |
| tres_per_node = "gres/gpu" | accepted; tres_per_node = "gres/gpu:t4:1" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Only per-node requests (--gres, --gpus-per-node) are rewritten; --gpus and --gpus-per-task are left alone.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
