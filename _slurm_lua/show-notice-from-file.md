---
layout: script
title: "Show a site notice on every submission"
seo_title: "Show a site notice on every submission - Slurm job_submit.lua"
description: "Print the contents of a small text file to each submitting user. A direct way to announce an upcoming outage or policy change to the people who are..."
summary: "Print the contents of a small text file to each submitting user. A direct way to announce an upcoming outage or policy change to the people who are actually using the cluster."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "show-notice-from-file.lua"
download: /assets/slurm-lua/show-notice-from-file.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua show a site notice on every submission", "slurm maintenance windows and time-of-day rules", "show notice from file"]
related:
  - { slug: close-partition-on-date, title: "Stop accepting jobs in a partition after a date" }
  - { slug: restrict-account-to-hours, title: "Limit an account to set hours of the day" }
  - { slug: warn-allocation-period-end, title: "Remind users before the allocation period ends" }
  - { slug: weekend-relaxed-time-cap, title: "Allow longer jobs at weekends" }
  - { slug: cli-show-notice, title: "Show a site notice in the client before submit" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download show-notice-from-file.lua](/assets/slurm-lua/show-notice-from-file.lua){: .download-link} 50 lines, Lua 5.1 to 5.4.

```lua
--[[
  show-notice-from-file.lua
  Show a site notice on every submission

  Print the contents of a small text file to each submitting user. A direct
  way to announce an upcoming outage or policy change to the people who are
  actually using the cluster.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/show-notice-from-file/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NOTICE_FILE = "/etc/slurm/submit_notice"
local MAX_LINES = 3 -- keep it short; people stop reading

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local fh = io.open(NOTICE_FILE, "r")
  if fh == nil then return slurm.SUCCESS end
  local shown = 0
  for line in fh:lines() do
    if line:match("%S") and shown < MAX_LINES then
      note("%s", line)
      shown = shown + 1
    end
  end
  fh:close()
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
| `NOTICE_FILE` | `"/etc/slurm/submit_notice"` |  |
| `MAX_LINES` | `3` | keep it short; people stop reading |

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
| a request with nothing set; /etc/slurm/submit_notice contains "Scratch purge on 15 Jan.\nSee https://hpc.e…" | accepted; message contains "Scratch purge on 15 Jan" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
