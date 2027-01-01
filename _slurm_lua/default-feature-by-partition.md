---
layout: script
title: "Add a default node feature per partition"
seo_title: "Add a default node feature per partition (job_submit.lua)"
description: "AND a feature onto every job in a partition that gave no constraint of its own, for example to keep jobs on the current CPU generation unless they ask for..."
summary: "AND a feature onto every job in a partition that gave no constraint of its own, for example to keep jobs on the current CPU generation unless they ask for something else."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-feature-by-partition.lua"
download: /assets/slurm-lua/default-feature-by-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add a default node feature per partition", "slurm constraints, features and node selection", "default feature by partition"]
related:
  - { slug: validate-feature-names, title: "Reject unknown node feature names" }
  - { slug: default-cpu-architecture, title: "Pin jobs to the default CPU architecture" }
  - { slug: reject-complex-constraints, title: "Reject complex --constraint expressions" }
  - { slug: add-ib-feature-for-multinode, title: "Require InfiniBand nodes for multi-node jobs" }
  - { slug: route-by-node-count, title: "Route jobs to a partition by node count" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-feature-by-partition.lua](/assets/slurm-lua/default-feature-by-partition.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-feature-by-partition.lua
  Add a default node feature per partition

  AND a feature onto every job in a partition that gave no constraint of its
  own, for example to keep jobs on the current CPU generation unless they
  ask for something else.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-feature-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULTS = { batch = "icelake", gpu = "a100" } -- partition -> feature

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.features ~= nil then return slurm.SUCCESS end
  local name = job_desc.partition or default_partition(part_list)
  if name and DEFAULTS[name] then job_desc.features = DEFAULTS[name] end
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
| `DEFAULTS` | `{ batch = "icelake", gpu = "a100" }` | partition -> feature |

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
| a request with nothing set | accepted; features = "icelake" |
| partition = "gpu" | accepted; features = "a100" |
| features = "skylake" | accepted; features = "skylake" |
| partition = "debug" | accepted; features left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
