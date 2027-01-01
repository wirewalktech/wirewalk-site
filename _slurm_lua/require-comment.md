---
layout: script
title: "Require a --comment on every job"
seo_title: "Require a --comment on every job - Slurm job_submit.lua"
description: "Reject jobs without a comment on clusters that use the comment field for a grant number or work description in usage reports."
summary: "Reject jobs without a comment on clusters that use the comment field for a grant number or work description in usage reports."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-comment.lua"
download: /assets/slurm-lua/require-comment.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a --comment on every job", "slurm job names, comments and mail", "require comment"]
related:
  - { slug: cap-comment-length, title: "Cap the length of job comments" }
  - { slug: require-ticket-in-comment, title: "Require a ticket number for restricted partitions" }
  - { slug: block-mail-to-other-users, title: "Allow job email only to the submitting user" }
  - { slug: strip-time-percent-mails, title: "Remove time-limit percentage notifications" }
  - { slug: tag-admin-comment-submit-host, title: "Record the submit host in the admin comment" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-comment.lua](/assets/slurm-lua/require-comment.lua){: .download-link} 42 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-comment.lua
  Require a --comment on every job

  Reject jobs without a comment on clusters that use the comment field for a
  grant number or work description in usage reports.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-comment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WHAT = "grant or work package"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.comment == nil or not job_desc.comment:match("%S") then
    return reject("Add --comment=\"%s\" to your submission.", WHAT)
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
| `WHAT` | `"grant or work package"` |  |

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
| a request with nothing set | rejected (slurm.ERROR) |
| comment = "  " | rejected (slurm.ERROR) |
| comment = "ERC-2026-114" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
