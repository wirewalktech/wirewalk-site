---
layout: script
title: "Require a GPU model in GPU requests"
seo_title: "Require a GPU model in GPU requests - Slurm job_submit.lua"
description: "On clusters with several GPU models, reject requests that do not name one. An untyped request lands on whatever is free, which makes run times and results..."
summary: "On clusters with several GPU models, reject requests that do not name one. An untyped request lands on whatever is free, which makes run times and results hard to compare."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-gpu-type.lua"
download: /assets/slurm-lua/require-gpu-type.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a gpu model in gpu requests", "slurm gpu requests", "require gpu type"]
related:
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
  - { slug: default-gpu-type, title: "Add a default GPU model to untyped requests" }
  - { slug: enforce-gres-binding, title: "Turn on --gres-flags=enforce-binding for GPU jobs" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-gpu-type.lua](/assets/slurm-lua/require-gpu-type.lua){: .download-link} 80 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-gpu-type.lua
  Require a GPU model in GPU requests

  On clusters with several GPU models, reject requests that do not name one.
  An untyped request lands on whatever is free, which makes run times and
  results hard to compare.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-gpu-type/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXAMPLE = "a100" -- model used in the help text
local AVAILABLE = "a100, l40s, t4" -- list shown to the user

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Count GPUs in one TRES string such as "gres/gpu:2" or "gres/gpu:a100:4,gres/tmp:1".
local function gpus_in(tres)
  local total = 0
  if tres == nil then return 0 end
  for item in string.gmatch(tres, "[^,]+") do
    if item:match("^gres/gpu") or item:match("^gpu") then
      total = total + (tonumber(item:match("[:=](%d+)$")) or 1)
    end
  end
  return total
end

-- GPUs requested per node, per job, per task or per socket, whichever the
-- user used. Returns 0 for a CPU-only job. The figure is per unit, not a
-- job total.
local function gpu_count(job_desc)
  return math.max(gpus_in(job_desc.tres_per_node), gpus_in(job_desc.tres_per_job),
                  gpus_in(job_desc.tres_per_task), gpus_in(job_desc.tres_per_socket))
end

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
  if gpu_count(job_desc) > 0 and gpu_type(job_desc) == nil then
    return reject("Name a GPU model, for example --gpus=%s:1. Available: %s.", EXAMPLE, AVAILABLE)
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
| `EXAMPLE` | `"a100"` | model used in the help text |
| `AVAILABLE` | `"a100, l40s, t4"` | list shown to the user |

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
| tres_per_job = "gres/gpu:2" | rejected (slurm.ERROR) |
| tres_per_job = "gres/gpu:a100:2" | accepted |
| tres_per_node = "gres/gpu:l40s:1" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
