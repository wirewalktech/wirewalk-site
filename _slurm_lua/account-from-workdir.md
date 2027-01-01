---
layout: script
title: "Derive the account from the project directory"
seo_title: "Derive the account from the project directory (job_submit.lua)"
description: "Set the account from the job's working directory when it sits under a project tree such as /projects/NAME, so jobs launched from a project's space are..."
summary: "Set the account from the job's working directory when it sits under a project tree such as /projects/NAME, so jobs launched from a project's space are charged to that project."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "account-from-workdir.lua"
download: /assets/slurm-lua/account-from-workdir.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua derive the account from the project directory", "slurm accounts, qos and wckeys", "account from workdir"]
related:
  - { slug: require-account-matches-workdir, title: "Require the account to match the project directory" }
  - { slug: preemptible-qos-requires-requeue, title: "Make jobs in the preemptible QOS requeueable" }
  - { slug: block-root-account, title: "Block user jobs charged to the root account" }
  - { slug: pick-highest-priority-qos, title: "Pick the user's highest-priority QOS automatically" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download account-from-workdir.lua](/assets/slurm-lua/account-from-workdir.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  account-from-workdir.lua
  Derive the account from the project directory

  Set the account from the job's working directory when it sits under a
  project tree such as /projects/NAME, so jobs launched from a project's
  space are charged to that project.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/account-from-workdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "^/projects/([%w_%-]+)" -- capture the account name from the path

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account ~= nil or job_desc.work_dir == nil then return slurm.SUCCESS end
  local project = job_desc.work_dir:match(PATTERN)
  if project then job_desc.account = project end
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
| `PATTERN` | `"^/projects/([%w_%-]+)"` | capture the account name from the path |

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
| work_dir = "/projects/genomics/run7" | accepted; account = "genomics" |
| work_dir = "/home/alice" | accepted; account left unset |
| work_dir = "/projects/genomics"; account = "physics" | accepted; account = "physics" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- If the derived name is not a valid account for the user, Slurm rejects the job with an invalid account error.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
