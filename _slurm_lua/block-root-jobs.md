---
layout: script
title: "Block jobs submitted as root"
seo_title: "Block jobs submitted as root - Slurm job_submit.lua"
description: "Reject jobs that would run as root unless they come from a listed partition. Protects against an administrator accidentally running a test job with full..."
summary: "Reject jobs that would run as root unless they come from a listed partition. Protects against an administrator accidentally running a test job with full privileges on compute nodes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-root-jobs.lua"
download: /assets/slurm-lua/block-root-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block jobs submitted as root", "slurm user and group access", "block root jobs"]
related:
  - { slug: block-system-uids, title: "Block jobs from system accounts" }
  - { slug: rate-limit-submissions, title: "Rate-limit job submissions per user" }
  - { slug: cap-queued-jobs-per-user, title: "Cap pending and running jobs per user" }
  - { slug: require-training-for-partition, title: "Require training before using a partition" }
  - { slug: block-root-account, title: "Block user jobs charged to the root account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-root-jobs.lua](/assets/slurm-lua/block-root-jobs.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-root-jobs.lua
  Block jobs submitted as root

  Reject jobs that would run as root unless they come from a listed
  partition. Protects against an administrator accidentally running a test
  job with full privileges on compute nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-root-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT_OK = { debug = true } -- partitions where root may run jobs
local ROOT_OK_NAMES = "debug"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.user_id ~= 0 then return slurm.SUCCESS end
  for _, name in ipairs(partitions_of(job_desc)) do
    if ROOT_OK[name] then return slurm.SUCCESS end
  end
  return reject("Root jobs are only accepted in: %s. Submit as yourself.", ROOT_OK_NAMES)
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
| `ROOT_OK` | `{ debug = true }` | partitions where root may run jobs |
| `ROOT_OK_NAMES` | `"debug"` |  |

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
| user_id = 0 | rejected (slurm.ERROR) |
| user_id = 0; partition = "debug" | accepted |
| user_id = 1000 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
