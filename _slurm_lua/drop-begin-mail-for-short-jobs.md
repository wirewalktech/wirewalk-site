---
layout: script
title: "Skip start notifications for short jobs"
seo_title: "Skip start notifications for short jobs - Slurm job_submit.lua"
description: "Remove the BEGIN notification from jobs shorter than a few minutes. The start and end mails otherwise arrive together and double the mail volume for nothing."
summary: "Remove the BEGIN notification from jobs shorter than a few minutes. The start and end mails otherwise arrive together and double the mail volume for nothing."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "drop-begin-mail-for-short-jobs.lua"
download: /assets/slurm-lua/drop-begin-mail-for-short-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua skip start notifications for short jobs", "slurm job names, comments and mail", "drop begin mail for short jobs"]
related:
  - { slug: require-comment, title: "Require a --comment on every job" }
  - { slug: cap-comment-length, title: "Cap the length of job comments" }
  - { slug: require-ticket-in-comment, title: "Require a ticket number for restricted partitions" }
  - { slug: block-mail-to-other-users, title: "Allow job email only to the submitting user" }
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download drop-begin-mail-for-short-jobs.lua](/assets/slurm-lua/drop-begin-mail-for-short-jobs.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  drop-begin-mail-for-short-jobs.lua
  Skip start notifications for short jobs

  Remove the BEGIN notification from jobs shorter than a few minutes. The
  start and end mails otherwise arrive together and double the mail volume
  for nothing.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/drop-begin-mail-for-short-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SHORT_MINUTES = 10

-- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
local function has_bit(value, bit)
  return math.floor(value / bit) % 2 == 1
end

local function clear_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value - bit end
  return value
end

local function check(job_desc, part_list, uid, job_rec)
  local t, m = job_desc.time_limit, job_desc.mail_type
  if m == slurm.NO_VAL16 or t == slurm.NO_VAL or t > SHORT_MINUTES then return slurm.SUCCESS end
  if has_bit(m, slurm.MAIL_JOB_BEGIN) then
    job_desc.mail_type = clear_bit(m, slurm.MAIL_JOB_BEGIN)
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
| `SHORT_MINUTES` | `10` |  |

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
| time_limit = 5; mail_type = 3 | accepted; mail_type = 2 |
| time_limit = 600; mail_type = 3 | accepted; mail_type = 3 |
| time_limit = 5 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
