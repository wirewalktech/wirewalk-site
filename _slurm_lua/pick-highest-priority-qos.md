---
layout: script
title: "Pick the user's highest-priority QOS automatically"
seo_title: "Pick the user's highest-priority QOS automatically"
description: "When no QOS is requested, choose the one with the highest priority among those attached to the user's association, using the controller's own QOS priority..."
summary: "When no QOS is requested, choose the one with the highest priority among those attached to the user's association, using the controller's own QOS priority values."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "pick-highest-priority-qos.lua"
download: /assets/slurm-lua/pick-highest-priority-qos.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua pick the user's highest-priority qos automatically", "slurm accounts, qos and wckeys", "pick highest priority qos"]
related:
  - { slug: require-account, title: "Require an explicit account on every job" }
  - { slug: default-account-by-gid, title: "Set the account from the primary group id" }
  - { slug: validate-account-format, title: "Validate the format of account names" }
  - { slug: reject-expired-accounts, title: "Reject jobs charged to expired accounts" }
  - { slug: block-user-priority-option, title: "Ignore user-supplied --priority values" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download pick-highest-priority-qos.lua](/assets/slurm-lua/pick-highest-priority-qos.lua){: .download-link} 51 lines, Lua 5.1 to 5.4.

```lua
--[[
  pick-highest-priority-qos.lua
  Pick the user's highest-priority QOS automatically

  When no QOS is requested, choose the one with the highest priority among
  those attached to the user's association, using the controller's own QOS
  priority values.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/pick-highest-priority-qos/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SKIP = { urgent = true } -- QOS names never chosen automatically

-- Split "a,b,c" into { "a", "b", "c" }.
local function split(str, sep)
  local out = {}
  if str == nil then return out end
  for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
    out[#out + 1] = item
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos ~= nil or job_desc.assoc_qos == nil then return slurm.SUCCESS end
  local best, best_prio = nil, -1
  for _, name in ipairs(split(job_desc.assoc_qos, ",")) do
    local prio = slurm.get_qos_priority(name)
    if not SKIP[name] and prio > best_prio then best, best_prio = name, prio end
  end
  if best then job_desc.qos = best end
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
| `SKIP` | `{ urgent = true }` | QOS names never chosen automatically |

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
| assoc_qos = "normal,high,urgent"; QOS priorities normal=10, high=100, urgent=1000 | accepted; qos = "high" |
| assoc_qos = "normal"; qos = "x" | accepted; qos = "x" |
| a request with nothing set | accepted; qos left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- slurm.get_qos_priority is not present in older Slurm releases; check your version's job_submit.lua example.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
