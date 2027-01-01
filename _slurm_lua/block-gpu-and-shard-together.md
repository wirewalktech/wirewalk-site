---
layout: script
title: "Reject jobs asking for both gpu and shard GRES"
seo_title: "Reject jobs asking for both gpu and shard GRES"
description: "Reject requests that combine whole GPUs with shard (or MPS) slices. Slurm does not allow both on the same node and the resulting error does not say why."
summary: "Reject requests that combine whole GPUs with shard (or MPS) slices. Slurm does not allow both on the same node and the resulting error does not say why."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-gpu-and-shard-together.lua"
download: /assets/slurm-lua/block-gpu-and-shard-together.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs asking for both gpu and shard gres", "slurm gpu requests", "block gpu and shard together"]
related:
  - { slug: cap-shard-request, title: "Cap GPU shard requests per job" }
  - { slug: set-gpu-bind-closest, title: "Bind tasks to their nearest GPU by default" }
  - { slug: allow-short-cpu-jobs-on-gpu-nodes, title: "Let only short CPU jobs onto GPU partitions" }
  - { slug: reject-gpu-count-zero, title: "Reject GPU requests with a count of zero" }
  - { slug: deprioritize-gpu-hoarding, title: "Add nice to jobs asking for many GPUs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-gpu-and-shard-together.lua](/assets/slurm-lua/block-gpu-and-shard-together.lua){: .download-link} 42 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-gpu-and-shard-together.lua
  Reject jobs asking for both gpu and shard GRES

  Reject requests that combine whole GPUs with shard (or MPS) slices. Slurm
  does not allow both on the same node and the resulting error does not say
  why.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-gpu-and-shard-together/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tres = (job_desc.tres_per_node or "") .. "," .. (job_desc.tres_per_job or "")
  local sliced = tres:find("gres/shard", 1, true) or tres:find("gres/mps", 1, true)
  if sliced and tres:find("gres/gpu", 1, true) then
    return reject("Ask for whole GPUs (gpu) or GPU slices (shard), not both in one job.")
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
| tres_per_node = "gres/gpu:1,gres/shard:4" | rejected (slurm.ERROR) |
| tres_per_node = "gres/shard:4" | accepted |
| tres_per_node = "gres/gpu:1" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
