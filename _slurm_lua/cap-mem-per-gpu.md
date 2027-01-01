---
layout: script
title: "Cap memory per GPU"
seo_title: "Cap memory per GPU - Slurm job_submit.lua"
description: "Reject --mem-per-gpu above the node's memory share per GPU, so one job cannot take a single GPU together with all of the node's memory."
summary: "Reject --mem-per-gpu above the node's memory share per GPU, so one job cannot take a single GPU together with all of the node's memory."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-mem-per-gpu.lua"
download: /assets/slurm-lua/cap-mem-per-gpu.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap memory per gpu", "slurm gpu requests", "cap mem per gpu"]
related:
  - { slug: require-gpu-type, title: "Require a GPU model in GPU requests" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
  - { slug: default-gpu-type, title: "Add a default GPU model to untyped requests" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-mem-per-gpu.lua](/assets/slurm-lua/cap-mem-per-gpu.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-mem-per-gpu.lua
  Cap memory per GPU

  Reject --mem-per-gpu above the node's memory share per GPU, so one job
  cannot take a single GPU together with all of the node's memory.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-mem-per-gpu/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MB_PER_GPU = 120000 -- MB

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local per_gpu = tonumber((job_desc.mem_per_tres or ""):match("gres/gpu:(%d+)"))
  if per_gpu and per_gpu > MAX_MB_PER_GPU then
    return reject("--mem-per-gpu=%dM is above the %dM limit per GPU.", per_gpu, MAX_MB_PER_GPU)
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
| `MAX_MB_PER_GPU` | `120000` | MB |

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
| mem_per_tres = "gres/gpu:500000" | rejected (slurm.ERROR) |
| mem_per_tres = "gres/gpu:60000" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
