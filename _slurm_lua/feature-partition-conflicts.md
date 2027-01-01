---
layout: script
title: "Reject features that do not exist in the partition"
seo_title: "Reject features that do not exist in the partition"
description: "Check requested features against a table of which features each partition has and reject impossible pairs such as an a100 constraint in the CPU partition."
summary: "Check requested features against a table of which features each partition has and reject impossible pairs such as an a100 constraint in the CPU partition."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "feature-partition-conflicts.lua"
download: /assets/slurm-lua/feature-partition-conflicts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject features that do not exist in the partition", "slurm constraints, features and node selection", "feature partition conflicts"]
related:
  - { slug: translate-feature-aliases, title: "Translate old feature names to current ones" }
  - { slug: exclusive-for-wide-jobs, title: "Make wide jobs exclusive automatically" }
  - { slug: block-exclusive-small-jobs, title: "Reject --exclusive on small jobs" }
  - { slug: block-oversubscribe, title: "Reject --oversubscribe requests" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download feature-partition-conflicts.lua](/assets/slurm-lua/feature-partition-conflicts.lua){: .download-link} 61 lines, Lua 5.1 to 5.4.

```lua
--[[
  feature-partition-conflicts.lua
  Reject features that do not exist in the partition

  Check requested features against a table of which features each partition
  has and reject impossible pairs such as an a100 constraint in the CPU
  partition.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/feature-partition-conflicts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PARTITION_FEATURES = {
  batch = { icelake = true, skylake = true, ib = true },
  gpu   = { a100 = true, t4 = true, ib = true },
}

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  local have = name and PARTITION_FEATURES[name]
  if have == nil then return slurm.SUCCESS end
  for feature in want:gmatch("[%a_][%w_%-%.]*") do
    if not have[feature] then
      return reject_with(slurm.ESLURM_INVALID_FEATURE, "No node in partition %s has feature '%s'.", name, feature)
    end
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
| `PARTITION_FEATURES` | `table, see script` |  |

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
| features = "a100" | rejected (slurm.ESLURM_INVALID_FEATURE) |
| features = "a100"; partition = "gpu" | accepted |
| features = "icelake&ib" | accepted |
| features = "zzz"; partition = "long" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
