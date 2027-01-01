---
layout: script
title: "Stop accepting jobs in a partition after a date"
seo_title: "Stop accepting jobs in a partition after a date"
description: "Reject submissions to partitions that are being retired once their closing date has passed, and warn during the run-up. Jobs already queued are not touched."
summary: "Reject submissions to partitions that are being retired once their closing date has passed, and warn during the run-up. Jobs already queued are not touched."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: maintenance
category_title: "Maintenance windows and time-of-day rules"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "close-partition-on-date.lua"
download: /assets/slurm-lua/close-partition-on-date.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua stop accepting jobs in a partition after a date", "slurm maintenance windows and time-of-day rules", "close partition on date"]
related:
  - { slug: restrict-account-to-hours, title: "Limit an account to set hours of the day" }
  - { slug: warn-allocation-period-end, title: "Remind users before the allocation period ends" }
  - { slug: weekend-relaxed-time-cap, title: "Allow longer jobs at weekends" }
  - { slug: block-submissions-flag-file, title: "Close the queue with a flag file" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download close-partition-on-date.lua](/assets/slurm-lua/close-partition-on-date.lua){: .download-link} 66 lines, Lua 5.1 to 5.4.

```lua
--[[
  close-partition-on-date.lua
  Stop accepting jobs in a partition after a date

  Reject submissions to partitions that are being retired once their closing
  date has passed, and warn during the run-up. Jobs already queued are not
  touched.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/close-partition-on-date/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CLOSING = { long = "2027-01-31" } -- partition -> last day it accepts jobs
local REPLACEMENT = "batch"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  local today = os.date("%Y-%m-%d")
  for _, name in ipairs(partitions_of(job_desc)) do
    local closes = CLOSING[name]
    if closes then
      if today > closes then
        return reject("Partition %s was retired on %s. Use %s instead.", name, closes, REPLACEMENT)
      end
      note("Partition %s will be retired on %s. Please move to %s.", name, closes, REPLACEMENT)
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

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `CLOSING` | `{ long = "2027-01-31" }` | partition -> last day it accepts jobs |
| `REPLACEMENT` | `"batch"` |  |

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
| partition = "long" | accepted; message contains "will be retired" |
| partition = "long"; at Wed 2027-02-10 16:00 UTC | rejected (slurm.ERROR) |
| partition = "batch" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
