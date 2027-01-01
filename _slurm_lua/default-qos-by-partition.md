---
layout: script
title: "Set the default QOS from the partition"
seo_title: "Set the default QOS from the partition - Slurm job_submit.lua"
description: "Assign a QOS based on the partition when the user gave none, so per-partition limits can live in QOS definitions without users having to type two options."
summary: "Assign a QOS based on the partition when the user gave none, so per-partition limits can live in QOS definitions without users having to type two options."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-qos-by-partition.lua"
download: /assets/slurm-lua/default-qos-by-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set the default qos from the partition", "slurm accounts, qos and wckeys", "default qos by partition"]
related:
  - { slug: qos-by-time-limit, title: "Assign a QOS from the job time limit" }
  - { slug: explain-qos-not-allowed, title: "Explain which QOS a user may request" }
  - { slug: block-suspended-associations, title: "Reject jobs from associations marked suspended" }
  - { slug: restrict-qos-to-accounts, title: "Restrict a QOS to listed accounts" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-qos-by-partition.lua](/assets/slurm-lua/default-qos-by-partition.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-qos-by-partition.lua
  Set the default QOS from the partition

  Assign a QOS based on the partition when the user gave none, so
  per-partition limits can live in QOS definitions without users having to
  type two options.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-qos-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_PARTITION = { debug = "debug", gpu = "gpu", long = "long" } -- partition -> QOS

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and BY_PARTITION[name] then job_desc.qos = BY_PARTITION[name] end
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
| `BY_PARTITION` | `{ debug = "debug", gpu = "gpu", long = "long" }` | partition -> QOS |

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
| partition = "gpu" | accepted; qos = "gpu" |
| a request with nothing set | accepted; qos left unset |
| partition = "gpu"; qos = "high" | accepted; qos = "high" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
