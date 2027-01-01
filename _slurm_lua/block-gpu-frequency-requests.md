---
layout: script
title: "Block --gpu-freq requests"
seo_title: "Block --gpu-freq requests - Slurm job_submit.lua"
description: "Refuse --gpu-freq. GPU clocks and power caps are set by the site; per-job values need extra privileges on the node and usually fail at launch."
summary: "Refuse --gpu-freq. GPU clocks and power caps are set by the site; per-job values need extra privileges on the node and usually fail at launch."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-gpu-frequency-requests.lua"
download: /assets/slurm-lua/block-gpu-frequency-requests.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block --gpu-freq requests", "slurm gpu requests", "block gpu frequency requests"]
related:
  - { slug: route-gpu-type-to-partition, title: "Route GPU jobs to a partition by GPU model" }
  - { slug: reject-mixed-gpu-options, title: "Reject jobs mixing several GPU options" }
  - { slug: assign-qos-to-gpu-jobs, title: "Assign a GPU QOS to jobs that request GPUs" }
  - { slug: require-cpu-per-gpu, title: "Require at least one CPU per GPU" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-gpu-frequency-requests.lua](/assets/slurm-lua/block-gpu-frequency-requests.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-gpu-frequency-requests.lua
  Block --gpu-freq requests

  Refuse --gpu-freq. GPU clocks and power caps are set by the site; per-job
  values need extra privileges on the node and usually fail at launch.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-gpu-frequency-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.tres_freq ~= nil and job_desc.tres_freq:find("gpu", 1, true) then
    return reject("--gpu-freq cannot be set per job on this cluster.")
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
| tres_freq = "gpu:high" | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
