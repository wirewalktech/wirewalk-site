---
layout: script
title: "Reject jobs charged to expired accounts"
seo_title: "Reject jobs charged to expired accounts - Slurm job_submit.lua"
description: "Refuse submissions against accounts whose end date has passed, from a table of dates in the script."
summary: "Refuse submissions against accounts whose end date has passed, from a table of dates in the script. The user is told the date and who to contact instead of getting a bare accounting error."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-expired-accounts.lua"
download: /assets/slurm-lua/reject-expired-accounts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs charged to expired accounts", "slurm accounts, qos and wckeys", "reject expired accounts"]
related:
  - { slug: require-qos, title: "Require an explicit QOS on every job" }
  - { slug: default-qos-by-partition, title: "Set the default QOS from the partition" }
  - { slug: qos-by-time-limit, title: "Assign a QOS from the job time limit" }
  - { slug: explain-qos-not-allowed, title: "Explain which QOS a user may request" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-expired-accounts.lua](/assets/slurm-lua/reject-expired-accounts.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-expired-accounts.lua
  Reject jobs charged to expired accounts

  Refuse submissions against accounts whose end date has passed, from a
  table of dates in the script. The user is told the date and who to contact
  instead of getting a bare accounting error.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-expired-accounts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXPIRES = { trial = "2026-12-31", proj123 = "2027-06-30" } -- account -> last valid day
local CONTACT = "Contact the HPC help desk to renew." -- appended to the message

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account
  local ends = account and EXPIRES[account]
  if ends and os.date("%Y-%m-%d") > ends then
    return reject("Account %s expired on %s. %s", account, ends, CONTACT)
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
| `EXPIRES` | `{ trial = "2026-12-31", proj123 = "2027-06-30" }` | account -> last valid day |
| `CONTACT` | `"Contact the HPC help desk to renew."` | appended to the message |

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
| account = "trial" | rejected (slurm.ERROR); message contains "2026-12-31" |
| account = "proj123" | accepted |
| account = "other" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Dates are compared in the controller's local time zone.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
