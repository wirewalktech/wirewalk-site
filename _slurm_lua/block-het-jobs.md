---
layout: script
title: "Block heterogeneous jobs"
seo_title: "Block heterogeneous jobs - Slurm job_submit.lua"
description: "Reject heterogeneous job submissions on clusters that do not support them operationally, with a pointer to the usual alternative."
summary: "Reject heterogeneous job submissions on clusters that do not support them operationally, with a pointer to the usual alternative."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-het-jobs.lua"
download: /assets/slurm-lua/block-het-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block heterogeneous jobs", "slurm containers, burst buffers and special flags", "block het jobs"]
related:
  - { slug: default-no-requeue, title: "Make jobs non-requeueable unless asked" }
  - { slug: block-immediate-option, title: "Block --immediate on batch partitions" }
  - { slug: block-acctg-freq, title: "Block user changes to accounting sample rates" }
  - { slug: cap-het-job-components, title: "Limit the number of heterogeneous job components" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-het-jobs.lua](/assets/slurm-lua/block-het-jobs.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-het-jobs.lua
  Block heterogeneous jobs

  Reject heterogeneous job submissions on clusters that do not support them
  operationally, with a pointer to the usual alternative.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-het-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local offset = job_desc.het_job_offset
  if offset ~= nil and offset ~= slurm.NO_VAL then
    return reject("Heterogeneous jobs are not supported here. Submit the components as separate jobs with --dependency.")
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

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| het_job_offset = 0 | rejected (slurm.ERROR) |
| het_job_offset = 1 | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
