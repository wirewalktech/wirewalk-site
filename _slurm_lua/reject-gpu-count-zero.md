---
layout: script
title: "Reject GPU requests with a count of zero"
seo_title: "Reject GPU requests with a count of zero (job_submit.lua)"
description: "Reject --gpus=0 and --gres=gpu:0. Some wrappers emit them when a variable is empty, and the job then runs without a GPU and fails an hour in."
summary: "Reject --gpus=0 and --gres=gpu:0. Some wrappers emit them when a variable is empty, and the job then runs without a GPU and fails an hour in."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-gpu-count-zero.lua"
download: /assets/slurm-lua/reject-gpu-count-zero.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject gpu requests with a count of zero", "slurm gpu requests", "reject gpu count zero"]
related:
  - { slug: require-gpu-in-gpu-partition, title: "Require a GPU request in GPU partitions" }
  - { slug: block-gpu-outside-gpu-partition, title: "Reject GPU requests outside GPU partitions" }
  - { slug: route-gpu-jobs-to-gpu-partition, title: "Send GPU jobs to the GPU partition automatically" }
  - { slug: cap-gpus-per-node, title: "Cap GPUs requested per node" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-gpu-count-zero.lua](/assets/slurm-lua/reject-gpu-count-zero.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-gpu-count-zero.lua
  Reject GPU requests with a count of zero

  Reject --gpus=0 and --gres=gpu:0. Some wrappers emit them when a variable
  is empty, and the job then runs without a GPU and fails an hour in.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-gpu-count-zero/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, tres in ipairs({ job_desc.tres_per_job or "", job_desc.tres_per_node or "", job_desc.tres_per_task or "" }) do
    for item in string.gmatch(tres, "[^,]+") do
      if item:match("^gres/gpu") and item:match(":0+$") then
        return reject("GPU count of 0 in '%s'. Remove the option or ask for at least one GPU.", item)
      end
    end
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
| tres_per_job = "gres/gpu:0" | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:a100:0" | rejected (slurm.ERROR) |
| tres_per_node = "gres/gpu:a100:10" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
