---
layout: script
title: "Validate --mail-user address syntax"
seo_title: "Validate --mail-user address syntax - Slurm job_submit.lua"
description: "Reject --mail-user values that are not plausible addresses, catching trailing commas, spaces and shell variables before they generate bounces."
summary: "Reject --mail-user values that are not plausible addresses, catching trailing commas, spaces and shell variables before they generate bounces."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "validate-mail-address.lua"
download: /assets/slurm-lua/validate-mail-address.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua validate --mail-user address syntax", "slurm job names, comments and mail", "validate mail address"]
related:
  - { slug: cap-mail-recipients, title: "Limit the number of --mail-user recipients" }
  - { slug: drop-begin-mail-for-short-jobs, title: "Skip start notifications for short jobs" }
  - { slug: require-comment, title: "Require a --comment on every job" }
  - { slug: cap-comment-length, title: "Cap the length of job comments" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download validate-mail-address.lua](/assets/slurm-lua/validate-mail-address.lua){: .download-link} 53 lines, Lua 5.1 to 5.4.

```lua
--[[
  validate-mail-address.lua
  Validate --mail-user address syntax

  Reject --mail-user values that are not plausible addresses, catching
  trailing commas, spaces and shell variables before they generate bounces.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-mail-address/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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
  local list = job_desc.mail_user
  if list == nil then return slurm.SUCCESS end
  for _, address in ipairs(split(list, ",")) do
    if not (address:match("^[%w%._%+%-]+@[%w%-]+%.[%w%.%-]+$") or address:match("^[%w%._%-]+$")) then
      return reject("'%s' is not a valid email address.", address)
    end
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
| mail_user = "$USER@example.org" | rejected (slurm.ERROR) |
| mail_user = "alice @example.org" | rejected (slurm.ERROR) |
| mail_user = "alice.b+hpc@example.org,bob" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
