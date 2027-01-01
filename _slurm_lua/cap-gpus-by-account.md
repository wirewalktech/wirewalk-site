---
layout: script
title: "Cap GPUs per job by charge account"
seo_title: "Cap GPUs per job by charge account - Slurm job_submit.lua"
description: "Apply a different per-job GPU ceiling to each account from a table in the script, with a default for accounts that are not listed."
summary: "Apply a different per-job GPU ceiling to each account from a table in the script, with a default for accounts that are not listed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-gpus-by-account.lua"
download: /assets/slurm-lua/cap-gpus-by-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap gpus per job by charge account", "slurm gpu requests", "cap gpus by account"]
related:
  - { slug: block-gpu-and-shard-together, title: "Reject jobs asking for both gpu and shard GRES" }
  - { slug: cap-shard-request, title: "Cap GPU shard requests per job" }
  - { slug: set-gpu-bind-closest, title: "Bind tasks to their nearest GPU by default" }
  - { slug: allow-short-cpu-jobs-on-gpu-nodes, title: "Let only short CPU jobs onto GPU partitions" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-gpus-by-account.lua](/assets/slurm-lua/cap-gpus-by-account.lua){: .download-link} 67 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-gpus-by-account.lua
  Cap GPUs per job by charge account

  Apply a different per-job GPU ceiling to each account from a table in the
  script, with a default for accounts that are not listed.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-gpus-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { ["ai-lab"] = 8, trial = 1 } -- GPUs per job, by account
local DEFAULT_CAP = 2 -- for accounts not listed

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

local function check(job_desc, part_list, uid, job_rec)
  local gpus = gpu_count(job_desc)
  if gpus == 0 then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  local cap = CAPS[account] or DEFAULT_CAP
  if gpus > cap then
    return reject("Account %s may use up to %d GPU(s) per job; you asked for %d.", account, cap, gpus)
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
| `CAPS` | `{ ["ai-lab"] = 8, trial = 1 }` | GPUs per job, by account |
| `DEFAULT_CAP` | `2` | for accounts not listed |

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
| tres_per_job = "gres/gpu:4" | rejected (slurm.ERROR) |
| tres_per_job = "gres/gpu:4"; account = "ai-lab" | accepted |
| tres_per_job = "gres/gpu:2"; account = "trial" | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
