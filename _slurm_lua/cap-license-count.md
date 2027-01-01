---
layout: script
title: "Cap licenses requested per job"
seo_title: "Cap licenses requested per job - Slurm job_submit.lua"
description: "Limit how many seats of any one license a single job may take, so one submission cannot hold the site's whole pool."
summary: "Limit how many seats of any one license a single job may take, so one submission cannot hold the site's whole pool."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-license-count.lua"
download: /assets/slurm-lua/cap-license-count.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap licenses requested per job", "slurm reservations and licenses", "cap license count"]
related:
  - { slug: add-filesystem-license, title: "Add a filesystem license to every job" }
  - { slug: filesystem-license-from-workdir, title: "Add a filesystem license based on the work directory" }
  - { slug: block-reservation-for-batch-arrays, title: "Keep job arrays out of course reservations" }
  - { slug: cap-job-size-in-reservation, title: "Cap job size inside shared reservations" }
  - { slug: cap-gpus-per-node, title: "Cap GPUs requested per node" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-license-count.lua](/assets/slurm-lua/cap-license-count.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-license-count.lua
  Cap licenses requested per job

  Limit how many seats of any one license a single job may take, so one
  submission cannot hold the site's whole pool.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-license-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { ansys = 4 } -- license -> max per job
local DEFAULT_CAP = 2

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.licenses
  if want == nil then return slurm.SUCCESS end
  for item in want:gmatch("[^,;|]+") do
    local name, count = item:match("^([^:=]+)[:=](%d+)$")
    local cap = name and (CAPS[name] or DEFAULT_CAP)
    if cap and tonumber(count) > cap then
      return reject("%s %s licenses requested; a job may take at most %d.", count, name, cap)
    end
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `CAPS` | `{ ansys = 4 }` | license -> max per job |
| `DEFAULT_CAP` | `2` |  |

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
| licenses = "ansys:16" | rejected (slurm.ERROR) |
| licenses = "ansys:4,matlab:1" | accepted |
| licenses = "matlab:3" | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
