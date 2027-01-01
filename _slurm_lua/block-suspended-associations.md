---
layout: script
title: "Reject jobs from associations marked suspended"
seo_title: "Reject jobs from associations marked suspended"
description: "Refuse submissions when the association's Comment field contains a keyword such as SUSPENDED."
summary: "Refuse submissions when the association's Comment field contains a keyword such as SUSPENDED. Gives administrators an on/off switch per user and account using sacctmgr alone."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-suspended-associations.lua"
download: /assets/slurm-lua/block-suspended-associations.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs from associations marked suspended", "slurm accounts, qos and wckeys", "block suspended associations"]
related:
  - { slug: restrict-qos-to-accounts, title: "Restrict a QOS to listed accounts" }
  - { slug: require-wckey, title: "Require a WCKey on every job" }
  - { slug: validate-wckey-format, title: "Validate the format of WCKeys" }
  - { slug: default-wckey-from-account, title: "Default the WCKey to the account name" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-suspended-associations.lua](/assets/slurm-lua/block-suspended-associations.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-suspended-associations.lua
  Reject jobs from associations marked suspended

  Refuse submissions when the association's Comment field contains a keyword
  such as SUSPENDED. Gives administrators an on/off switch per user and
  account using sacctmgr alone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-suspended-associations/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KEYWORD = "SUSPENDED" -- looked for in the association comment, case-insensitive

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local comment = job_desc.assoc_comment
  if comment ~= nil and comment:upper():find(KEYWORD, 1, true) then
    return reject("Submissions for this account are suspended: %s", comment)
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
| `KEYWORD` | `"SUSPENDED"` | looked for in the association comment, case-insensitive |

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
| assoc_comment = "suspended: over quota, ticket 4411" | rejected (slurm.ERROR) |
| assoc_comment = "PI: Dr. Lee" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
