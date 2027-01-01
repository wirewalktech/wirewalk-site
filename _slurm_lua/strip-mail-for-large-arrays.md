---
layout: script
title: "Turn off email for large job arrays"
seo_title: "Turn off email for large job arrays - Slurm job_submit.lua"
description: "Clear mail notifications on arrays above a size threshold. One message per task from a ten-thousand-task array gets the site's mail relay blocklisted."
summary: "Clear mail notifications on arrays above a size threshold. One message per task from a ten-thousand-task array gets the site's mail relay blocklisted."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "strip-mail-for-large-arrays.lua"
download: /assets/slurm-lua/strip-mail-for-large-arrays.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua turn off email for large job arrays", "slurm job names, comments and mail", "strip mail for large arrays"]
related:
  - { slug: restrict-mail-domains, title: "Allow job email only to approved domains" }
  - { slug: default-mail-domain, title: "Complete bare user names in --mail-user" }
  - { slug: default-mail-on-failure, title: "Send mail on failure when an address is given" }
  - { slug: disable-job-mail, title: "Disable job email notifications" }
  - { slug: nice-large-arrays, title: "Add a nice value to large job arrays" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download strip-mail-for-large-arrays.lua](/assets/slurm-lua/strip-mail-for-large-arrays.lua){: .download-link} 67 lines, Lua 5.1 to 5.4.

```lua
--[[
  strip-mail-for-large-arrays.lua
  Turn off email for large job arrays

  Clear mail notifications on arrays above a size threshold. One message per
  task from a ten-thousand-task array gets the site's mail relay
  blocklisted.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strip-mail-for-large-arrays/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MAILING_TASKS = 20

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Task count and throttle of an array spec such as "0-999%50" or "1,5,9-20:2".
-- Returns nil when the spec cannot be parsed.
local function array_size(spec)
  if spec == nil then return nil end
  local body, throttle = spec:match("^([^%%]+)%%(%d+)$")
  if not body then body = spec end
  local count = 0
  for part in string.gmatch(body, "[^,]+") do
    local lo, hi, step = part:match("^(%d+)%-(%d+):(%d+)$")
    if not lo then lo, hi = part:match("^(%d+)%-(%d+)$") end
    if lo then
      step = tonumber(step) or 1
      if step < 1 or tonumber(hi) < tonumber(lo) then return nil end
      count = count + math.floor((tonumber(hi) - tonumber(lo)) / step) + 1
    elseif part:match("^%d+$") then
      count = count + 1
    else
      return nil
    end
  end
  return count, tonumber(throttle)
end

local function check(job_desc, part_list, uid, job_rec)
  local count = array_size(job_desc.array_inx)
  if count and count > MAX_MAILING_TASKS and job_desc.mail_type ~= 0 and job_desc.mail_type ~= slurm.NO_VAL16 then
    job_desc.mail_type = 0
    note("Email notifications were turned off for this %d-task array.", count)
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
| `MAX_MAILING_TASKS` | `20` |  |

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
| array_inx = "1-1000"; mail_type = 6 | accepted; mail_type = 0 |
| array_inx = "1-10"; mail_type = 6 | accepted; mail_type = 6 |
| mail_type = 6 | accepted; mail_type = 6 |
| array_inx = "1-1000" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
