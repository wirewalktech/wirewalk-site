---
layout: script
title: "Route GPU jobs to a partition by GPU model"
seo_title: "Route GPU jobs to a partition by GPU model (job_submit.lua)"
description: "Pick the partition from the GPU model the job names, when the user gave no partition. One partition per GPU generation stays manageable without users..."
summary: "Pick the partition from the GPU model the job names, when the user gave no partition. One partition per GPU generation stays manageable without users memorizing the mapping."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-gpu-type-to-partition.lua"
download: /assets/slurm-lua/route-gpu-type-to-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua route gpu jobs to a partition by gpu model", "slurm gpu requests", "route gpu type to partition"]
related:
  - { slug: reject-mixed-gpu-options, title: "Reject jobs mixing several GPU options" }
  - { slug: assign-qos-to-gpu-jobs, title: "Assign a GPU QOS to jobs that request GPUs" }
  - { slug: require-cpu-per-gpu, title: "Require at least one CPU per GPU" }
  - { slug: cap-gpus-by-account, title: "Cap GPUs per job by charge account" }
  - { slug: route-by-time-limit, title: "Route jobs to a partition by time limit" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-gpu-type-to-partition.lua](/assets/slurm-lua/route-gpu-type-to-partition.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-gpu-type-to-partition.lua
  Route GPU jobs to a partition by GPU model

  Pick the partition from the GPU model the job names, when the user gave no
  partition. One partition per GPU generation stays manageable without users
  memorizing the mapping.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-gpu-type-to-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_TYPE = { a100 = "gpu", t4 = "debug" } -- GPU model -> partition

-- GPU model named in the request ("a100" in "gres/gpu:a100:2"), or nil.
local function gpu_type(job_desc)
  local fields = { job_desc.tres_per_node, job_desc.tres_per_job,
                   job_desc.tres_per_task, job_desc.tres_per_socket }
  for i = 1, 4 do
    local tres = fields[i]
    if tres ~= nil then
      for item in string.gmatch(tres, "[^,]+") do
        local t = item:match("^gres/gpu:([%a_][%w_%-]*)") or item:match("^gpu:([%a_][%w_%-]*)")
        if t then return t end
      end
    end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local t = gpu_type(job_desc)
  local target = t and BY_TYPE[t]
  if target then job_desc.partition = target end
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
| `BY_TYPE` | `{ a100 = "gpu", t4 = "debug" }` | GPU model -> partition |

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
| tres_per_job = "gres/gpu:a100:1" | accepted; partition = "gpu" |
| tres_per_job = "gres/gpu:t4:1" | accepted; partition = "debug" |
| tres_per_job = "gres/gpu:1" | accepted; partition left unset |
| tres_per_job = "gres/gpu:a100:1"; partition = "long" | accepted; partition = "long" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
