---
layout: script
title: "Block jobs from system accounts"
seo_title: "Block jobs from system accounts - Slurm job_submit.lua"
description: "Reject jobs from low-numbered system uids such as daemons and service accounts. A compromised service account should not be able to reach the compute..."
summary: "Reject jobs from low-numbered system uids such as daemons and service accounts. A compromised service account should not be able to reach the compute nodes through the scheduler."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-system-uids.lua"
download: /assets/slurm-lua/block-system-uids.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block jobs from system accounts", "slurm user and group access", "block system uids"]
related:
  - { slug: rate-limit-submissions, title: "Rate-limit job submissions per user" }
  - { slug: cap-queued-jobs-per-user, title: "Cap pending and running jobs per user" }
  - { slug: require-training-for-partition, title: "Require training before using a partition" }
  - { slug: block-users-over-quota, title: "Reject jobs from users over their storage quota" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-system-uids.lua](/assets/slurm-lua/block-system-uids.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-system-uids.lua
  Block jobs from system accounts

  Reject jobs from low-numbered system uids such as daemons and service
  accounts. A compromised service account should not be able to reach the
  compute nodes through the scheduler.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-system-uids/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_UID = 1000 -- first uid of real users
local ALLOWED = { [450] = true } -- service uids that do run jobs (e.g. a CI account)

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local id = job_desc.user_id
  if id ~= 0 and id < MIN_UID and not ALLOWED[id] then
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "System accounts cannot submit jobs.")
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
| `MIN_UID` | `1000` | first uid of real users |
| `ALLOWED` | `{ [450] = true }` | service uids that do run jobs (e.g. a CI account) |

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
| user_id = 48 | rejected (slurm.ESLURM_ACCESS_DENIED) |
| user_id = 450 | accepted |
| user_id = 1000 | accepted |
| user_id = 0 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
