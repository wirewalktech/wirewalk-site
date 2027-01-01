---
layout: script
title: "Cap the number of tasks in a job array"
seo_title: "Cap the number of tasks in a job array - Slurm job_submit.lua"
description: "Reject job arrays with more tasks than a site limit, with a message that says how many were asked for. Tighter and clearer than relying on MaxArraySize alone."
summary: "Reject job arrays with more tasks than a site limit, with a message that says how many were asked for. Tighter and clearer than relying on MaxArraySize alone."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-array-size.lua"
download: /assets/slurm-lua/cap-array-size.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap the number of tasks in a job array", "slurm job arrays and dependencies", "cap array size"]
related:
  - { slug: require-array-throttle, title: "Require a concurrency limit on large arrays" }
  - { slug: add-default-array-throttle, title: "Add a default throttle to unthrottled arrays" }
  - { slug: cap-array-throttle, title: "Cap the array throttle value" }
  - { slug: cap-array-max-index, title: "Reject array indexes above MaxArraySize" }
  - { slug: cap-task-count, title: "Cap the number of tasks per job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-array-size.lua](/assets/slurm-lua/cap-array-size.lua){: .download-link} 67 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-array-size.lua
  Cap the number of tasks in a job array

  Reject job arrays with more tasks than a site limit, with a message that
  says how many were asked for. Tighter and clearer than relying on
  MaxArraySize alone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-array-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TASKS = 10000 -- tasks per array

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
  local count = array_size(job_desc.array_inx)
  if count and count > MAX_TASKS then
    return reject("This array has %d tasks; the limit is %d. Split it or pack several runs into each task.", count, MAX_TASKS)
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
| `MAX_TASKS` | `10000` | tasks per array |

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
| array_inx = "0-19999" | rejected (slurm.ERROR) |
| array_inx = "1-10000" | accepted |
| array_inx = "1-100000:10" | accepted |
| array_inx = "1,2,3" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
