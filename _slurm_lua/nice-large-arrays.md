---
layout: script
title: "Add a nice value to large job arrays"
seo_title: "Add a nice value to large job arrays - Slurm job_submit.lua"
description: "Lower the priority of big job arrays a little by adding a nice value, so a ten-thousand-task array does not sit in front of everyone's single jobs."
summary: "Lower the priority of big job arrays a little by adding a nice value, so a ten-thousand-task array does not sit in front of everyone's single jobs."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "nice-large-arrays.lua"
download: /assets/slurm-lua/nice-large-arrays.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add a nice value to large job arrays", "slurm priority, nice and holds", "nice large arrays"]
related:
  - { slug: nice-by-job-size, title: "Scale nice value with job size" }
  - { slug: nice-by-account, title: "Apply a nice value by charge account" }
  - { slug: site-factor-by-account, title: "Set the site priority factor by account" }
  - { slug: site-factor-short-jobs, title: "Boost short jobs with the site priority factor" }
  - { slug: require-array-throttle, title: "Require a concurrency limit on large arrays" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download nice-large-arrays.lua](/assets/slurm-lua/nice-large-arrays.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  nice-large-arrays.lua
  Add a nice value to large job arrays

  Lower the priority of big job arrays a little by adding a nice value, so a
  ten-thousand-task array does not sit in front of everyone's single jobs.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-large-arrays/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BIG_ARRAY = 1000 -- tasks
local ARRAY_NICE = 500 -- nice value added

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.array_inx == nil or job_desc.nice ~= slurm.NO_VAL then return slurm.SUCCESS end
  local lo, hi = job_desc.array_inx:match("^(%d+)%-(%d+)")
  if lo and tonumber(hi) - tonumber(lo) + 1 >= BIG_ARRAY then
    job_desc.nice = slurm.NICE_OFFSET + ARRAY_NICE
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
| `BIG_ARRAY` | `1000` | tasks |
| `ARRAY_NICE` | `500` | nice value added |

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
| array_inx = "1-5000" | accepted; nice = 2147484148 |
| array_inx = "1-10" | accepted; nice left unset |
| array_inx = "1-5000"; nice = 2147483653 | accepted; nice = 2147483653 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
