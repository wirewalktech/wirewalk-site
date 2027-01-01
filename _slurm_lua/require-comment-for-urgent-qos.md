---
layout: script
title: "Require a justification for the urgent QOS"
seo_title: "Require a justification for the urgent QOS (job_submit.lua)"
description: "Accept the urgent QOS only when the job carries a --comment explaining why. The comment ends up in accounting, so reviews of urgent usage have something..."
summary: "Accept the urgent QOS only when the job carries a --comment explaining why. The comment ends up in accounting, so reviews of urgent usage have something to read."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-comment-for-urgent-qos.lua"
download: /assets/slurm-lua/require-comment-for-urgent-qos.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a justification for the urgent qos", "slurm accounts, qos and wckeys", "require comment for urgent qos"]
related:
  - { slug: account-from-workdir, title: "Derive the account from the project directory" }
  - { slug: require-account-matches-workdir, title: "Require the account to match the project directory" }
  - { slug: preemptible-qos-requires-requeue, title: "Make jobs in the preemptible QOS requeueable" }
  - { slug: block-root-account, title: "Block user jobs charged to the root account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-comment-for-urgent-qos.lua](/assets/slurm-lua/require-comment-for-urgent-qos.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-comment-for-urgent-qos.lua
  Require a justification for the urgent QOS

  Accept the urgent QOS only when the job carries a --comment explaining
  why. The comment ends up in accounting, so reviews of urgent usage have
  something to read.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-comment-for-urgent-qos/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local URGENT_QOS = "urgent"
local MIN_LENGTH = 15 -- shortest acceptable justification

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos == URGENT_QOS and (job_desc.comment == nil or #job_desc.comment < MIN_LENGTH) then
    return reject("QOS %s needs a reason: add --comment=\"why this is urgent\" (at least %d characters).", URGENT_QOS, MIN_LENGTH)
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
| `URGENT_QOS` | `"urgent"` |  |
| `MIN_LENGTH` | `15` | shortest acceptable justification |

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
| qos = "urgent" | rejected (slurm.ERROR) |
| qos = "urgent"; comment = "asap" | rejected (slurm.ERROR) |
| qos = "urgent"; comment = "paper deadline Friday, reviewer runs" | accepted |
| qos = "normal" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
