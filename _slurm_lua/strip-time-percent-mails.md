---
layout: script
title: "Remove time-limit percentage notifications"
seo_title: "Remove time-limit percentage notifications (job_submit.lua)"
description: "Drop the TIME_LIMIT_50, 80 and 90 notifications while keeping begin, end and fail. Each is one more message per job, and on long arrays they add up fast."
summary: "Drop the TIME_LIMIT_50, 80 and 90 notifications while keeping begin, end and fail. Each is one more message per job, and on long arrays they add up fast."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "strip-time-percent-mails.lua"
download: /assets/slurm-lua/strip-time-percent-mails.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua remove time-limit percentage notifications", "slurm job names, comments and mail", "strip time percent mails"]
related:
  - { slug: require-job-name, title: "Require a meaningful job name" }
  - { slug: cap-job-name-length, title: "Cap the length of job names" }
  - { slug: sanitize-job-name, title: "Replace awkward characters in job names" }
  - { slug: prefix-job-name-with-account, title: "Prefix job names with the account" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download strip-time-percent-mails.lua](/assets/slurm-lua/strip-time-percent-mails.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  strip-time-percent-mails.lua
  Remove time-limit percentage notifications

  Drop the TIME_LIMIT_50, 80 and 90 notifications while keeping begin, end
  and fail. Each is one more message per job, and on long arrays they add up
  fast.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strip-time-percent-mails/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function clear_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value - bit end
  return value
end

local function check(job_desc, part_list, uid, job_rec)
  local m = job_desc.mail_type
  if m == 0 or m == slurm.NO_VAL16 then return slurm.SUCCESS end
  local cleaned = m
  for _, bit in ipairs({ slurm.MAIL_JOB_TIME50, slurm.MAIL_JOB_TIME80, slurm.MAIL_JOB_TIME890, slurm.MAIL_JOB_TIME100 }) do
    cleaned = clear_bit(cleaned, bit)
  end
  if cleaned ~= m then job_desc.mail_type = cleaned end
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
| mail_type = 194 | accepted; mail_type = 2 |
| mail_type = 6 | accepted; mail_type = 6 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The 90% constant is spelled MAIL_JOB_TIME890 in the Slurm Lua API; the script uses that spelling on purpose.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
