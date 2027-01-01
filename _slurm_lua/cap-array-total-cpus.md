---
layout: script
title: "Cap total CPUs across a job array"
seo_title: "Cap total CPUs across a job array - Slurm job_submit.lua"
description: "Limit tasks multiplied by CPUs per task for a whole array, taking the throttle into account when one is set, so an array cannot claim more cores at once..."
summary: "Limit tasks multiplied by CPUs per task for a whole array, taking the throttle into account when one is set, so an array cannot claim more cores at once than policy allows."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-array-total-cpus.lua"
download: /assets/slurm-lua/cap-array-total-cpus.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap total cpus across a job array", "slurm job arrays and dependencies", "cap array total cpus"]
related:
  - { slug: validate-dependency-syntax, title: "Validate --dependency strings at submit time" }
  - { slug: cap-dependency-count, title: "Limit how many jobs one job may depend on" }
  - { slug: kill-jobs-with-invalid-dependency, title: "Cancel jobs whose dependency can never be met" }
  - { slug: restrict-dependency-types, title: "Allow only selected dependency types" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-array-total-cpus.lua](/assets/slurm-lua/cap-array-total-cpus.lua){: .download-link} 80 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-array-total-cpus.lua
  Cap total CPUs across a job array

  Limit tasks multiplied by CPUs per task for a whole array, taking the
  throttle into account when one is set, so an array cannot claim more cores
  at once than policy allows.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-array-total-cpus/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CPUS = 2000 -- simultaneous CPUs per array

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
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
  if not count then return slurm.SUCCESS end
  local at_once = math.min(count, throttle or count)
  local cpus = at_once * cpu_count(job_desc)
  if cpus > MAX_CPUS then
    return reject("This array could run on %d CPUs at once; the limit is %d. Add or lower the %%N throttle.", cpus, MAX_CPUS)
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
| `MAX_CPUS` | `2000` | simultaneous CPUs per array |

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
| array_inx = "1-1000"; cpus_per_task = 8 | rejected (slurm.ERROR) |
| array_inx = "1-1000%100"; cpus_per_task = 8 | accepted |
| array_inx = "1-10" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
