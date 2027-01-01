---
layout: script
title: "Block user jobs charged to the root account"
seo_title: "Block user jobs charged to the root account (job_submit.lua)"
description: "Reject jobs from ordinary users that name the root account. It exists on every cluster, carries no limits and should only be used by administrators."
summary: "Reject jobs from ordinary users that name the root account. It exists on every cluster, carries no limits and should only be used by administrators."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-root-account.lua"
download: /assets/slurm-lua/block-root-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block user jobs charged to the root account", "slurm accounts, qos and wckeys", "block root account"]
related:
  - { slug: pick-highest-priority-qos, title: "Pick the user's highest-priority QOS automatically" }
  - { slug: require-account, title: "Require an explicit account on every job" }
  - { slug: default-account-by-gid, title: "Set the account from the primary group id" }
  - { slug: validate-account-format, title: "Validate the format of account names" }
  - { slug: cli-default-account-from-file, title: "Read the default account from a per-user file" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-root-account.lua](/assets/slurm-lua/block-root-account.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-root-account.lua
  Block user jobs charged to the root account

  Reject jobs from ordinary users that name the root account. It exists on
  every cluster, carries no limits and should only be used by
  administrators.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-root-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account == "root" and uid ~= 0 then
    return reject_with(slurm.ESLURM_INVALID_ACCOUNT, "The root account is for administrators.")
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
| account = "root" | rejected (slurm.ESLURM_INVALID_ACCOUNT) |
| account = "root"; submitted by root | accepted |
| account = "proj123" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
