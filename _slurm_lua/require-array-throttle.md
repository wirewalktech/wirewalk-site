---
layout: script
title: "Require a concurrency limit on large arrays"
seo_title: "Require a concurrency limit on large arrays (job_submit.lua)"
description: "Reject arrays above a size threshold unless they set a throttle (the %N suffix). Unthrottled arrays can flood a filesystem or a license server the moment..."
summary: "Reject arrays above a size threshold unless they set a throttle (the %N suffix). Unthrottled arrays can flood a filesystem or a license server the moment they start."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-array-throttle.lua"
download: /assets/slurm-lua/require-array-throttle.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a concurrency limit on large arrays", "slurm job arrays and dependencies", "require array throttle"]
related:
  - { slug: add-default-array-throttle, title: "Add a default throttle to unthrottled arrays" }
  - { slug: cap-array-throttle, title: "Cap the array throttle value" }
  - { slug: cap-array-max-index, title: "Reject array indexes above MaxArraySize" }
  - { slug: cap-array-task-time, title: "Cap the time limit of array tasks" }
  - { slug: nice-large-arrays, title: "Add a nice value to large job arrays" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-array-throttle.lua](/assets/slurm-lua/require-array-throttle.lua){: .download-link} 69 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-array-throttle.lua
  Require a concurrency limit on large arrays

  Reject arrays above a size threshold unless they set a throttle (the %N
  suffix). Unthrottled arrays can flood a filesystem or a license server the
  moment they start.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-array-throttle/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BIG_ARRAY = 500 -- arrays this large need a throttle
local SUGGESTED = 50 -- throttle shown in the hint

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  local count, throttle = array_size(job_desc.array_inx)
  if count and count >= BIG_ARRAY and not throttle then
    return reject("Arrays of %d or more tasks must set a limit on simultaneous tasks, for example --array=%s%%%d.",
                  BIG_ARRAY, job_desc.array_inx, SUGGESTED)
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
| `BIG_ARRAY` | `500` | arrays this large need a throttle |
| `SUGGESTED` | `50` | throttle shown in the hint |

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
| array_inx = "1-1000" | rejected (slurm.ERROR); message contains "1-1000%50" |
| array_inx = "1-1000%100" | accepted |
| array_inx = "1-100" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
