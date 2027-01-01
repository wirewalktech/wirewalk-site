---
layout: script
title: "Disable job email notifications"
seo_title: "Disable job email notifications - Slurm job_submit.lua"
description: "Clear --mail-type on every submission for clusters with no outbound mail. Users are told once per submission so they do not wait for messages that will..."
summary: "Clear --mail-type on every submission for clusters with no outbound mail. Users are told once per submission so they do not wait for messages that will never arrive."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "disable-job-mail.lua"
download: /assets/slurm-lua/disable-job-mail.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua disable job email notifications", "slurm job names, comments and mail", "disable job mail"]
related:
  - { slug: validate-mail-address, title: "Validate --mail-user address syntax" }
  - { slug: cap-mail-recipients, title: "Limit the number of --mail-user recipients" }
  - { slug: drop-begin-mail-for-short-jobs, title: "Skip start notifications for short jobs" }
  - { slug: require-comment, title: "Require a --comment on every job" }
  - { slug: mailprog-log-only, title: "MailProg: log notifications instead of mailing" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download disable-job-mail.lua](/assets/slurm-lua/disable-job-mail.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  disable-job-mail.lua
  Disable job email notifications

  Clear --mail-type on every submission for clusters with no outbound mail.
  Users are told once per submission so they do not wait for messages that
  will never arrive.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/disable-job-mail/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALTERNATIVE = "Use squeue or sacct to follow your job."

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.mail_type ~= 0 and job_desc.mail_type ~= slurm.NO_VAL16 then
    job_desc.mail_type = 0
    note("This cluster does not send job email. %s", ALTERNATIVE)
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
| `ALTERNATIVE` | `"Use squeue or sacct to follow your job."` |  |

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
| mail_type = 7 | accepted; mail_type = 0 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
