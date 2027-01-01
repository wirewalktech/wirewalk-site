---
layout: script
title: "Restrict GPU models to certain accounts"
seo_title: "Restrict GPU models to certain accounts - Slurm job_submit.lua"
description: "Allow premium GPU models only for listed accounts. Everyone else is told which models they can use, without needing a separate partition per GPU type."
summary: "Allow premium GPU models only for listed accounts. Everyone else is told which models they can use, without needing a separate partition per GPU type."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-gpu-type-by-account.lua"
download: /assets/slurm-lua/restrict-gpu-type-by-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua restrict gpu models to certain accounts", "slurm gpu requests", "restrict gpu type by account"]
related:
  - { slug: default-gpu-type, title: "Add a default GPU model to untyped requests" }
  - { slug: enforce-gres-binding, title: "Turn on --gres-flags=enforce-binding for GPU jobs" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
  - { slug: require-time-limit-gpu, title: "Require a time limit on GPU jobs" }
  - { slug: block-account-in-partition, title: "Block certain accounts from certain partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-gpu-type-by-account.lua](/assets/slurm-lua/restrict-gpu-type-by-account.lua){: .download-link} 65 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-gpu-type-by-account.lua
  Restrict GPU models to certain accounts

  Allow premium GPU models only for listed accounts. Everyone else is told
  which models they can use, without needing a separate partition per GPU
  type.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-gpu-type-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local RESTRICTED = {                      -- GPU model -> accounts allowed to use it
  a100 = { ["ai-lab"] = true, physics = true },
}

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
  local allowed = t and RESTRICTED[t]
  if allowed == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not allowed[account] then
    return reject("GPU model %s is not available to account %s.", t, account)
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
| `RESTRICTED` | `table, see script` | GPU model -> accounts allowed to use it |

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
| tres_per_job = "gres/gpu:a100:1" | rejected (slurm.ERROR) |
| tres_per_job = "gres/gpu:a100:1"; account = "ai-lab" | accepted |
| tres_per_job = "gres/gpu:t4:1" | accepted |
| tres_per_job = "gres/gpu:1" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- An untyped request can still land on a restricted model. Combine with a rule that requires a GPU type.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
