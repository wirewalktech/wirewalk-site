---
layout: script
title: "Limit the number of --mail-user recipients"
seo_title: "Limit the number of --mail-user recipients (job_submit.lua)"
description: "Cap how many addresses a job may notify. Long recipient lists turn job mail into a group mailing list run from the scheduler."
summary: "Cap how many addresses a job may notify. Long recipient lists turn job mail into a group mailing list run from the scheduler."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-mail-recipients.lua"
download: /assets/slurm-lua/cap-mail-recipients.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit the number of --mail-user recipients", "slurm job names, comments and mail", "cap mail recipients"]
related:
  - { slug: drop-begin-mail-for-short-jobs, title: "Skip start notifications for short jobs" }
  - { slug: require-comment, title: "Require a --comment on every job" }
  - { slug: cap-comment-length, title: "Cap the length of job comments" }
  - { slug: require-ticket-in-comment, title: "Require a ticket number for restricted partitions" }
  - { slug: cap-node-count, title: "Cap the number of nodes per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-mail-recipients.lua](/assets/slurm-lua/cap-mail-recipients.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-mail-recipients.lua
  Limit the number of --mail-user recipients

  Cap how many addresses a job may notify. Long recipient lists turn job
  mail into a group mailing list run from the scheduler.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-mail-recipients/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_RECIPIENTS = 2

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Split "a,b,c" into { "a", "b", "c" }.
local function split(str, sep)
  local out = {}
  if str == nil then return out end
  for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
    out[#out + 1] = item
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.mail_user ~= nil and #split(job_desc.mail_user, ",") > MAX_RECIPIENTS then
    return reject("At most %d email recipients per job.", MAX_RECIPIENTS)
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
| `MAX_RECIPIENTS` | `2` |  |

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
| mail_user = "a@x.org,b@x.org,c@x.org" | rejected (slurm.ERROR) |
| mail_user = "a@x.org,b@x.org" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
