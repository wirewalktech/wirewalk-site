---
layout: script
title: "Close the queue with a flag file"
seo_title: "Close the queue with a flag file - Slurm job_submit.lua"
description: "Reject all user submissions while a flag file exists, showing the file's contents as the reason."
summary: "Reject all user submissions while a flag file exists, showing the file's contents as the reason. Touch the file to close the queue and delete it to reopen; nothing else changes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-submissions-flag-file.lua"
download: /assets/slurm-lua/block-submissions-flag-file.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua close the queue with a flag file", "slurm maintenance windows and time-of-day rules", "block submissions flag file"]
related:
  - { slug: hold-submissions-flag-file, title: "Accept but hold jobs while a flag file exists" }
  - { slug: defer-partition-to-night, title: "Defer jobs in a night partition until evening" }
  - { slug: defer-large-jobs-to-night, title: "Start large jobs only outside working hours" }
  - { slug: daytime-time-cap, title: "Apply a shorter time cap during working hours" }
  - { slug: warn-mem-near-node-size, title: "Warn when --mem is close to a whole node" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-submissions-flag-file.lua](/assets/slurm-lua/block-submissions-flag-file.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-submissions-flag-file.lua
  Close the queue with a flag file

  Reject all user submissions while a flag file exists, showing the file's
  contents as the reason. Touch the file to close the queue and delete it to
  reopen; nothing else changes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-submissions-flag-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FLAG_FILE = "/etc/slurm/queue_closed"
local DEFAULT_REASON = "Job submission is temporarily closed for maintenance."

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  if uid == 0 then return slurm.SUCCESS end
  local fh = io.open(FLAG_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local reason = fh:read("*l")
  fh:close()
  if reason == nil or reason == "" then reason = DEFAULT_REASON end
  return reject_with(slurm.ESLURM_SUBMISSIONS_DISABLED, "%s", reason)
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
| `FLAG_FILE` | `"/etc/slurm/queue_closed"` |  |
| `DEFAULT_REASON` | `"Job submission is temporarily closed for maintenance."` |  |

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
| a request with nothing set; /etc/slurm/queue_closed contains "Storage upgrade until 18:00" | rejected (slurm.ESLURM_SUBMISSIONS_DISABLED); message contains "Storage upgrade until 18:00" |
| a request with nothing set; /etc/slurm/queue_closed contains nothing | rejected (slurm.ESLURM_SUBMISSIONS_DISABLED); message contains "temporarily closed" |
| a request with nothing set | accepted |
| a request with nothing set; submitted by root; /etc/slurm/queue_closed contains "x" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
