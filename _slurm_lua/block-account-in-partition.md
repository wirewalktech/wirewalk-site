---
layout: script
title: "Block certain accounts from certain partitions"
seo_title: "Block certain accounts from certain partitions"
description: "Keep listed accounts out of listed partitions with a clear message, for cases where AllowAccounts would need every other account spelled out."
summary: "Keep listed accounts out of listed partitions with a clear message, for cases where AllowAccounts would need every other account spelled out."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-account-in-partition.lua"
download: /assets/slurm-lua/block-account-in-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block certain accounts from certain partitions", "slurm partition routing", "block account in partition"]
related:
  - { slug: route-by-time-limit, title: "Route jobs to a partition by time limit" }
  - { slug: route-bigmem-by-memory, title: "Route large-memory jobs to the bigmem partition" }
  - { slug: route-by-node-count, title: "Route jobs to a partition by node count" }
  - { slug: reject-unknown-partition, title: "Reject unknown or inaccessible partition names" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-account-in-partition.lua](/assets/slurm-lua/block-account-in-partition.lua){: .download-link} 57 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-account-in-partition.lua
  Block certain accounts from certain partitions

  Keep listed accounts out of listed partitions with a clear message, for
  cases where AllowAccounts would need every other account spelled out.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-account-in-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BLOCKED = {                       -- partition -> accounts kept out
  gpu = { teaching = true, trial = true },
}

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account or ""
  for _, name in ipairs(partitions_of(job_desc)) do
    if BLOCKED[name] and BLOCKED[name][account] then
      return reject("Account %s cannot submit to partition %s.", account, name)
    end
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BLOCKED` | `table, see script` | partition -> accounts kept out |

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
| partition = "gpu"; account = "trial" | rejected (slurm.ERROR) |
| partition = "gpu"; account = "ai-lab" | accepted |
| partition = "batch"; account = "trial" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
