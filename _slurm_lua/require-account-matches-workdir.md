---
layout: script
title: "Require the account to match the project directory"
seo_title: "Require the account to match the project directory"
description: "Reject jobs run from one project's directory but charged to another project. Catches copied scripts that still carry the previous project's -A line."
summary: "Reject jobs run from one project's directory but charged to another project. Catches copied scripts that still carry the previous project's -A line."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-account-matches-workdir.lua"
download: /assets/slurm-lua/require-account-matches-workdir.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require the account to match the project directory", "slurm accounts, qos and wckeys", "require account matches workdir"]
related:
  - { slug: preemptible-qos-requires-requeue, title: "Make jobs in the preemptible QOS requeueable" }
  - { slug: block-root-account, title: "Block user jobs charged to the root account" }
  - { slug: pick-highest-priority-qos, title: "Pick the user's highest-priority QOS automatically" }
  - { slug: require-account, title: "Require an explicit account on every job" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-account-matches-workdir.lua](/assets/slurm-lua/require-account-matches-workdir.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-account-matches-workdir.lua
  Require the account to match the project directory

  Reject jobs run from one project's directory but charged to another
  project. Catches copied scripts that still carry the previous project's -A
  line.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-account-matches-workdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATTERN = "^/projects/([%w_%-]+)"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.account == nil or job_desc.work_dir == nil then return slurm.SUCCESS end
  local project = job_desc.work_dir:match(PATTERN)
  if project and project ~= job_desc.account then
    return reject("This job runs in /projects/%s but charges account %s. Fix -A or the directory.", project, job_desc.account)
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
| `PATTERN` | `"^/projects/([%w_%-]+)"` |  |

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
| work_dir = "/projects/genomics/x"; account = "physics" | rejected (slurm.ERROR) |
| work_dir = "/projects/genomics/x"; account = "genomics" | accepted |
| work_dir = "/home/alice"; account = "physics" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
