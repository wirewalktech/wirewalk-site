---
layout: script
title: "Cancel jobs whose dependency can never be met"
seo_title: "Cancel jobs whose dependency can never be met (job_submit.lua)"
description: "Set the kill-on-invalid-dependency flag on every job with a dependency, unless the user chose otherwise."
summary: "Set the kill-on-invalid-dependency flag on every job with a dependency, unless the user chose otherwise. Jobs waiting on a failed parent are cancelled instead of pending forever."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "kill-jobs-with-invalid-dependency.lua"
download: /assets/slurm-lua/kill-jobs-with-invalid-dependency.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cancel jobs whose dependency can never be met", "slurm job arrays and dependencies", "kill jobs with invalid dependency"]
related:
  - { slug: restrict-dependency-types, title: "Allow only selected dependency types" }
  - { slug: reject-dependency-on-missing-job, title: "Reject dependencies on jobs that do not exist" }
  - { slug: dependency-same-user-only, title: "Allow dependencies only on your own jobs" }
  - { slug: reject-unparseable-array-spec, title: "Reject malformed --array specifications" }
  - { slug: pick-partition-by-walltime-fit, title: "Pick the first partition whose MaxTime fits the job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download kill-jobs-with-invalid-dependency.lua](/assets/slurm-lua/kill-jobs-with-invalid-dependency.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  kill-jobs-with-invalid-dependency.lua
  Cancel jobs whose dependency can never be met

  Set the kill-on-invalid-dependency flag on every job with a dependency,
  unless the user chose otherwise. Jobs waiting on a failed parent are
  cancelled instead of pending forever.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/kill-jobs-with-invalid-dependency/
  Wirewalk Advisory. Provided as is, without warranty.
]]


-- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
local function has_bit(value, bit)
  return math.floor(value / bit) % 2 == 1
end

local function set_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value end
  return value + bit
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.dependency ~= nil and not has_bit(job_desc.bitflags, slurm.NO_KILL_INV_DEP) then
    job_desc.bitflags = set_bit(job_desc.bitflags, slurm.KILL_INV_DEP)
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

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| dependency = "afterok:5" | accepted; bitflags = 1 |
| dependency = "afterok:5"; bitflags = 2 | accepted; bitflags = 2 |
| a request with nothing set | accepted; bitflags left unset |

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
