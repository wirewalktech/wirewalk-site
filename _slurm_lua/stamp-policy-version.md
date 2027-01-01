---
layout: script
title: "Stamp the policy version on every job"
seo_title: "Stamp the policy version on every job - Slurm job_submit.lua"
description: "Append the version of your job_submit policy to each job's admin comment. When a rule changes, accounting shows exactly which jobs were admitted under..."
summary: "Append the version of your job_submit policy to each job's admin comment. When a rule changes, accounting shows exactly which jobs were admitted under which version."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "stamp-policy-version.lua"
download: /assets/slurm-lua/stamp-policy-version.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua stamp the policy version on every job", "slurm logging and audit", "stamp policy version"]
related:
  - { slug: log-interactive-sessions, title: "Log interactive session requests" }
  - { slug: log-every-submission, title: "Log one line per job submission" }
  - { slug: log-job-modifications, title: "Log who changes which job fields" }
  - { slug: tag-admin-comment-submit-host, title: "Record the submit host in the admin comment" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download stamp-policy-version.lua](/assets/slurm-lua/stamp-policy-version.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  stamp-policy-version.lua
  Stamp the policy version on every job

  Append the version of your job_submit policy to each job's admin comment.
  When a rule changes, accounting shows exactly which jobs were admitted
  under which version.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/stamp-policy-version/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local POLICY_VERSION = "2027.01" -- bump whenever the rules change

local function check(job_desc, part_list, uid, job_rec)
  local tag = "policy=" .. POLICY_VERSION
  if job_desc.admin_comment == nil then job_desc.admin_comment = tag
  elseif not job_desc.admin_comment:find(tag, 1, true) then job_desc.admin_comment = job_desc.admin_comment .. " " .. tag end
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
| `POLICY_VERSION` | `"2027.01"` | bump whenever the rules change |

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
| a request with nothing set | accepted; admin_comment = "policy=2027.01" |
| admin_comment = "x" | accepted; admin_comment = "x policy=2027.01" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
