---
layout: script
title: "Block --nodelist for ordinary users"
seo_title: "Block --nodelist for ordinary users - Slurm job_submit.lua"
description: "Reject --nodelist from non-administrators. Jobs pinned to named nodes defeat the scheduler and are a common cause of single nodes with long private queues."
summary: "Reject --nodelist from non-administrators. Jobs pinned to named nodes defeat the scheduler and are a common cause of single nodes with long private queues."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-nodelist-requests.lua"
download: /assets/slurm-lua/block-nodelist-requests.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block --nodelist for ordinary users", "slurm constraints, features and node selection", "block nodelist requests"]
related:
  - { slug: cap-excluded-nodes, title: "Limit how many nodes a job may exclude" }
  - { slug: cap-switch-wait, title: "Cap --switches count and wait time" }
  - { slug: prefer-newer-nodes, title: "Prefer newer nodes with a soft constraint" }
  - { slug: feature-partition-conflicts, title: "Reject features that do not exist in the partition" }
  - { slug: block-reboot-flag, title: "Block --reboot for ordinary users" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-nodelist-requests.lua](/assets/slurm-lua/block-nodelist-requests.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-nodelist-requests.lua
  Block --nodelist for ordinary users

  Reject --nodelist from non-administrators. Jobs pinned to named nodes
  defeat the scheduler and are a common cause of single nodes with long
  private queues.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-nodelist-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ADMIN_UIDS = { 900 } -- service accounts allowed to pin nodes, besides root

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- root and the listed service accounts skip the policy.
local function is_admin_uid(uid)
  if uid == 0 then return true end
  for _, id in ipairs(ADMIN_UIDS or {}) do
    if id == uid then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.req_nodes ~= nil and not is_admin_uid(uid) then
    return reject("--nodelist is not available. Use --constraint to choose a node type.")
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
| `ADMIN_UIDS` | `{ 900 }` | service accounts allowed to pin nodes, besides root |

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
| req_nodes = "node017" | rejected (slurm.ERROR) |
| req_nodes = "node017"; submitted by root | accepted |
| req_nodes = "node017"; submitted by uid 900 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
