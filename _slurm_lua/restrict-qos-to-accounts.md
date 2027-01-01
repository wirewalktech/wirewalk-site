---
layout: script
title: "Restrict a QOS to listed accounts"
seo_title: "Restrict a QOS to listed accounts - Slurm job_submit.lua"
description: "Allow selected QOS names only for particular accounts from a table in the script, as a quick override on top of what the accounting database grants."
summary: "Allow selected QOS names only for particular accounts from a table in the script, as a quick override on top of what the accounting database grants."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-qos-to-accounts.lua"
download: /assets/slurm-lua/restrict-qos-to-accounts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua restrict a qos to listed accounts", "slurm accounts, qos and wckeys", "restrict qos to accounts"]
related:
  - { slug: require-wckey, title: "Require a WCKey on every job" }
  - { slug: validate-wckey-format, title: "Validate the format of WCKeys" }
  - { slug: default-wckey-from-account, title: "Default the WCKey to the account name" }
  - { slug: normalize-account-case, title: "Lowercase account names in submissions" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-qos-to-accounts.lua](/assets/slurm-lua/restrict-qos-to-accounts.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-qos-to-accounts.lua
  Restrict a QOS to listed accounts

  Allow selected QOS names only for particular accounts from a table in the
  script, as a quick override on top of what the accounting database grants.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-qos-to-accounts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local RESTRICTED = { urgent = { physics = true } } -- QOS -> accounts allowed

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local allowed = job_desc.qos and RESTRICTED[job_desc.qos]
  if allowed == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not allowed[account] then
    return reject_with(slurm.ESLURM_INVALID_QOS, "QOS %s is not available to account %s.", job_desc.qos, account)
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
| `RESTRICTED` | `{ urgent = { physics = true } }` | QOS -> accounts allowed |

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
| qos = "urgent" | rejected (slurm.ESLURM_INVALID_QOS) |
| qos = "urgent"; account = "physics" | accepted |
| qos = "normal" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
