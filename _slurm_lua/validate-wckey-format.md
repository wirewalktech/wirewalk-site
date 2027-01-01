---
layout: script
title: "Validate the format of WCKeys"
seo_title: "Validate the format of WCKeys - Slurm job_submit.lua"
description: "Check --wckey against a naming pattern so free-text values do not pollute the accounting database with hundreds of one-off keys."
summary: "Check --wckey against a naming pattern so free-text values do not pollute the accounting database with hundreds of one-off keys."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "validate-wckey-format.lua"
download: /assets/slurm-lua/validate-wckey-format.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua validate the format of wckeys", "slurm accounts, qos and wckeys", "validate wckey format"]
related:
  - { slug: default-wckey-from-account, title: "Default the WCKey to the account name" }
  - { slug: normalize-account-case, title: "Lowercase account names in submissions" }
  - { slug: limit-high-priority-qos-size, title: "Limit the size of jobs in a high-priority QOS" }
  - { slug: require-comment-for-urgent-qos, title: "Require a justification for the urgent QOS" }
  - { slug: validate-dependency-syntax, title: "Validate --dependency strings at submit time" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download validate-wckey-format.lua](/assets/slurm-lua/validate-wckey-format.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  validate-wckey-format.lua
  Validate the format of WCKeys

  Check --wckey against a naming pattern so free-text values do not pollute
  the accounting database with hundreds of one-off keys.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-wckey-format/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "^wp%d+$" -- Lua pattern
local EXAMPLE = "wp12"

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local key = job_desc.wckey
  if key ~= nil and not key:match(PATTERN) then
    return reject_with(slurm.ESLURM_INVALID_WCKEY, "WCKey '%s' is not valid. Expected something like %s.", key, EXAMPLE)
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
| `PATTERN` | `"^wp%d+$"` | Lua pattern |
| `EXAMPLE` | `"wp12"` |  |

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
| wckey = "my stuff" | rejected (slurm.ESLURM_INVALID_WCKEY) |
| wckey = "wp12" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
