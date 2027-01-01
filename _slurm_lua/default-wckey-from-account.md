---
layout: script
title: "Default the WCKey to the account name"
seo_title: "Default the WCKey to the account name - Slurm job_submit.lua"
description: "Set the WCKey to the account name when none is given, so WCKey-based reports have no empty rows while users who need a finer key can still set one."
summary: "Set the WCKey to the account name when none is given, so WCKey-based reports have no empty rows while users who need a finer key can still set one."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-wckey-from-account.lua"
download: /assets/slurm-lua/default-wckey-from-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua default the wckey to the account name", "slurm accounts, qos and wckeys", "default wckey from account"]
related:
  - { slug: normalize-account-case, title: "Lowercase account names in submissions" }
  - { slug: limit-high-priority-qos-size, title: "Limit the size of jobs in a high-priority QOS" }
  - { slug: require-comment-for-urgent-qos, title: "Require a justification for the urgent QOS" }
  - { slug: account-from-workdir, title: "Derive the account from the project directory" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-wckey-from-account.lua](/assets/slurm-lua/default-wckey-from-account.lua){: .download-link} 35 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-wckey-from-account.lua
  Default the WCKey to the account name

  Set the WCKey to the account name when none is given, so WCKey-based
  reports have no empty rows while users who need a finer key can still set
  one.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-wckey-from-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.wckey == nil then
    local account = job_desc.account or job_desc.default_account
    if account then job_desc.wckey = account end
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
| account = "physics" | accepted; wckey = "physics" |
| a request with nothing set | accepted; wckey = "proj123" |
| wckey = "wp1" | accepted; wckey = "wp1" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
