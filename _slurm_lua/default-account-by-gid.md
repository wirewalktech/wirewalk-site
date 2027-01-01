---
layout: script
title: "Set the account from the primary group id"
seo_title: "Set the account from the primary group id (job_submit.lua)"
description: "Fill in the account from a table of group ids when none was given, for sites whose accounts mirror Unix groups but whose users have no default association..."
summary: "Fill in the account from a table of group ids when none was given, for sites whose accounts mirror Unix groups but whose users have no default association set."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-account-by-gid.lua"
download: /assets/slurm-lua/default-account-by-gid.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set the account from the primary group id", "slurm accounts, qos and wckeys", "default account by gid"]
related:
  - { slug: validate-account-format, title: "Validate the format of account names" }
  - { slug: reject-expired-accounts, title: "Reject jobs charged to expired accounts" }
  - { slug: require-qos, title: "Require an explicit QOS on every job" }
  - { slug: default-qos-by-partition, title: "Set the default QOS from the partition" }
  - { slug: restrict-partition-to-gids, title: "Restrict partitions by primary group id" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-account-by-gid.lua](/assets/slurm-lua/default-account-by-gid.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-account-by-gid.lua
  Set the account from the primary group id

  Fill in the account from a table of group ids when none was given, for
  sites whose accounts mirror Unix groups but whose users have no default
  association set.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-account-by-gid/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_GID = { [2001] = "physics", [2002] = "ai-lab" } -- primary gid -> account

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account == nil and BY_GID[job_desc.group_id] then
    job_desc.account = BY_GID[job_desc.group_id]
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
| `BY_GID` | `{ [2001] = "physics", [2002] = "ai-lab" }` | primary gid -> account |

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
| group_id = 2001 | accepted; account = "physics" |
| group_id = 999 | accepted; account left unset |
| group_id = 2001; account = "x" | accepted; account = "x" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
