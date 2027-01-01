---
layout: script
title: "Choose the default partition from the account"
seo_title: "Choose the default partition from the account (job_submit.lua)"
description: "When no partition is named, pick one from the charge account. Useful where each department owns a partition and users should land on their own hardware by..."
summary: "When no partition is named, pick one from the charge account. Useful where each department owns a partition and users should land on their own hardware by default."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-partition-by-account.lua"
download: /assets/slurm-lua/default-partition-by-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua choose the default partition from the account", "slurm partition routing", "default partition by account"]
related:
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
  - { slug: warn-partition-down, title: "Warn when a job targets a partition that is down" }
  - { slug: route-serial-jobs, title: "Route single-core jobs to a serial partition" }
  - { slug: route-array-jobs, title: "Route job arrays to a high-throughput partition" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-partition-by-account.lua](/assets/slurm-lua/default-partition-by-account.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-partition-by-account.lua
  Choose the default partition from the account

  When no partition is named, pick one from the charge account. Useful where
  each department owns a partition and users should land on their own
  hardware by default.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-partition-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_ACCOUNT = { ["ai-lab"] = "gpu", genomics = "bigmem" } -- account -> partition

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account
  local target = account and BY_ACCOUNT[account]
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
| `BY_ACCOUNT` | `{ ["ai-lab"] = "gpu", genomics = "bigmem" }` | account -> partition |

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
| account = "ai-lab" | accepted; partition = "gpu" |
| account = "genomics" | accepted; partition = "bigmem" |
| a request with nothing set | accepted; partition left unset |
| account = "ai-lab"; partition = "debug" | accepted; partition = "debug" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
