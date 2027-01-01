---
layout: script
title: "Reject unknown GPU model names"
seo_title: "Reject unknown GPU model names - Slurm job_submit.lua"
description: "Check the GPU model in a request against the list the cluster actually has, and reject typos such as a10 for a100 with a list of valid names."
summary: "Check the GPU model in a request against the list the cluster actually has, and reject typos such as a10 for a100 with a list of valid names."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "allow-gpu-types-list.lua"
download: /assets/slurm-lua/allow-gpu-types-list.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject unknown gpu model names", "slurm gpu requests", "allow gpu types list"]
related:
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
  - { slug: default-gpu-type, title: "Add a default GPU model to untyped requests" }
  - { slug: enforce-gres-binding, title: "Turn on --gres-flags=enforce-binding for GPU jobs" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
  - { slug: reject-unknown-partition, title: "Reject unknown or inaccessible partition names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download allow-gpu-types-list.lua](/assets/slurm-lua/allow-gpu-types-list.lua){: .download-link} 60 lines, Lua 5.1 to 5.4.

```lua
--[[
  allow-gpu-types-list.lua
  Reject unknown GPU model names

  Check the GPU model in a request against the list the cluster actually
  has, and reject typos such as a10 for a100 with a list of valid names.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/allow-gpu-types-list/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local VALID = { a100 = true, l40s = true, t4 = true } -- GPU types defined in gres.conf
local VALID_NAMES = "a100, l40s, t4" -- shown to the user

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  local t = gpu_type(job_desc)
  if t ~= nil and not VALID[t] then
    return reject("Unknown GPU model '%s'. Valid models: %s.", t, VALID_NAMES)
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
| `VALID` | `{ a100 = true, l40s = true, t4 = true }` | GPU types defined in gres.conf |
| `VALID_NAMES` | `"a100, l40s, t4"` | shown to the user |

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
| tres_per_job = "gres/gpu:a10:1" | rejected (slurm.ERROR) |
| tres_per_job = "gres/gpu:a100:1" | accepted |
| tres_per_job = "gres/gpu:4" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
