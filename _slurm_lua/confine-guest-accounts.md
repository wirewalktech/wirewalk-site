---
layout: script
title: "Confine guest users to one partition"
seo_title: "Confine guest users to one partition - Slurm job_submit.lua"
description: "Force jobs from guest or workshop logins, recognized by user name pattern, into a single partition with small limits regardless of what they request."
summary: "Force jobs from guest or workshop logins, recognized by user name pattern, into a single partition with small limits regardless of what they request."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "confine-guest-accounts.lua"
download: /assets/slurm-lua/confine-guest-accounts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua confine guest users to one partition", "slurm user and group access", "confine guest accounts"]
related:
  - { slug: cap-cpus-for-listed-users, title: "Apply per-user CPU caps from a table" }
  - { slug: block-job-submission-from-jobs, title: "Block sbatch from inside running jobs" }
  - { slug: deny-user-list, title: "Reject submissions from users in a deny file" }
  - { slug: allow-user-list, title: "Accept submissions only from an allow list" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download confine-guest-accounts.lua](/assets/slurm-lua/confine-guest-accounts.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  confine-guest-accounts.lua
  Confine guest users to one partition

  Force jobs from guest or workshop logins, recognized by user name pattern,
  into a single partition with small limits regardless of what they request.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/confine-guest-accounts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GUEST_PATTERN = "^guest%d+$"
local GUEST_PARTITION = "debug"
local MAX_MINUTES = 30

local function check(job_desc, part_list, uid, job_rec)
  local user = job_desc.user_name or ""
  if not user:match(GUEST_PATTERN) then return slurm.SUCCESS end
  job_desc.partition = GUEST_PARTITION
  if job_desc.time_limit == slurm.NO_VAL or job_desc.time_limit > MAX_MINUTES then
    job_desc.time_limit = MAX_MINUTES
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
| `GUEST_PATTERN` | `"^guest%d+$"` |  |
| `GUEST_PARTITION` | `"debug"` |  |
| `MAX_MINUTES` | `30` |  |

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
| user_name = "guest07"; partition = "gpu"; time_limit = 600 | accepted; partition = "debug"; time_limit = 30 |
| user_name = "guest07" | accepted; partition = "debug"; time_limit = 30 |
| user_name = "alice"; partition = "gpu" | accepted; partition = "gpu" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
