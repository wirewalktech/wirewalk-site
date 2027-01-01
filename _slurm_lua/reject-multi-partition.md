---
layout: script
title: "Reject jobs that list several partitions"
seo_title: "Reject jobs that list several partitions (job_submit.lua)"
description: "Refuse -p with a comma-separated list. Sites that charge differently per partition, or that route jobs themselves, need each job tied to exactly one."
summary: "Refuse -p with a comma-separated list. Sites that charge differently per partition, or that route jobs themselves, need each job tied to exactly one."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-multi-partition.lua"
download: /assets/slurm-lua/reject-multi-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs that list several partitions", "slurm partition routing", "reject multi partition"]
related:
  - { slug: cap-partition-list-length, title: "Limit how many partitions a job may list" }
  - { slug: alias-retired-partitions, title: "Rewrite retired partition names to new ones" }
  - { slug: default-partition-by-account, title: "Choose the default partition from the account" }
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-multi-partition.lua](/assets/slurm-lua/reject-multi-partition.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-multi-partition.lua
  Reject jobs that list several partitions

  Refuse -p with a comma-separated list. Sites that charge differently per
  partition, or that route jobs themselves, need each job tied to exactly
  one.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-multi-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil and job_desc.partition:find(",", 1, true) then
    return reject("Submit to one partition at a time; '%s' lists several.", job_desc.partition)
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
| partition = "batch,gpu" | rejected (slurm.ERROR) |
| partition = "batch" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
