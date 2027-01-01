---
layout: script
title: "Limit how many nodes a job may exclude"
seo_title: "Limit how many nodes a job may exclude - Slurm job_submit.lua"
description: "Reject --exclude lists that name more than a few nodes or use wide ranges. Excluding half the cluster is a back door to choosing nodes by hand."
summary: "Reject --exclude lists that name more than a few nodes or use wide ranges. Excluding half the cluster is a back door to choosing nodes by hand."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-excluded-nodes.lua"
download: /assets/slurm-lua/cap-excluded-nodes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit how many nodes a job may exclude", "slurm constraints, features and node selection", "cap excluded nodes"]
related:
  - { slug: cap-switch-wait, title: "Cap --switches count and wait time" }
  - { slug: prefer-newer-nodes, title: "Prefer newer nodes with a soft constraint" }
  - { slug: feature-partition-conflicts, title: "Reject features that do not exist in the partition" }
  - { slug: translate-feature-aliases, title: "Translate old feature names to current ones" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-excluded-nodes.lua](/assets/slurm-lua/cap-excluded-nodes.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-excluded-nodes.lua
  Limit how many nodes a job may exclude

  Reject --exclude lists that name more than a few nodes or use wide ranges.
  Excluding half the cluster is a back door to choosing nodes by hand.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-excluded-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_EXCLUDED = 4

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local list = job_desc.exc_nodes
  if list == nil then return slurm.SUCCESS end
  local count = 0
  for item in list:gmatch("[^,]+") do
    local lo, hi = item:match("%[(%d+)%-(%d+)%]")
    if lo then count = count + tonumber(hi) - tonumber(lo) + 1 else count = count + 1 end
  end
  if count > MAX_EXCLUDED then
    return reject("--exclude names about %d nodes; at most %d may be excluded. Report bad nodes to the HPC team instead.", count, MAX_EXCLUDED)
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
| `MAX_EXCLUDED` | `4` |  |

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
| exc_nodes = "node[001-100]" | rejected (slurm.ERROR) |
| exc_nodes = "node001,node002" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The count is an estimate. Comma lists inside brackets, such as node[1,3,5], are counted as single items.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
