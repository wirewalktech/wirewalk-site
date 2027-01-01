---
layout: script
title: "Explain which QOS a user may request"
seo_title: "Explain which QOS a user may request - Slurm job_submit.lua"
description: "Reject a QOS that is not attached to the user's association and list the ones that are. The stock error only says the QOS is invalid."
summary: "Reject a QOS that is not attached to the user's association and list the ones that are. The stock error only says the QOS is invalid."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "explain-qos-not-allowed.lua"
download: /assets/slurm-lua/explain-qos-not-allowed.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua explain which qos a user may request", "slurm accounts, qos and wckeys", "explain qos not allowed"]
related:
  - { slug: block-suspended-associations, title: "Reject jobs from associations marked suspended" }
  - { slug: restrict-qos-to-accounts, title: "Restrict a QOS to listed accounts" }
  - { slug: require-wckey, title: "Require a WCKey on every job" }
  - { slug: validate-wckey-format, title: "Validate the format of WCKeys" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download explain-qos-not-allowed.lua](/assets/slurm-lua/explain-qos-not-allowed.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
--[[
  explain-qos-not-allowed.lua
  Explain which QOS a user may request

  Reject a QOS that is not attached to the user's association and list the
  ones that are. The stock error only says the QOS is invalid.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/explain-qos-not-allowed/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

-- Split "a,b,c" into { "a", "b", "c" }.
local function split(str, sep)
  local out = {}
  if str == nil then return out end
  for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
    out[#out + 1] = item
  end
  return out
end

local function contains(list, value)
  for _, v in ipairs(list) do
    if v == value then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  local qos, allowed = job_desc.qos, job_desc.assoc_qos
  if qos == nil or allowed == nil then return slurm.SUCCESS end
  if not contains(split(allowed, ","), qos) then
    return reject_with(slurm.ESLURM_INVALID_QOS, "QOS '%s' is not available to you. You can use: %s.", qos, allowed)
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
| qos = "high"; assoc_qos = "normal,long" | rejected (slurm.ESLURM_INVALID_QOS) |
| qos = "long"; assoc_qos = "normal,long" | accepted |
| qos = "high" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
