---
layout: script
title: "Block user --cpu-freq requests"
seo_title: "Block user --cpu-freq requests - Slurm job_submit.lua"
description: "Refuse --cpu-freq on submission. On clusters where the governor is managed centrally, user frequency requests either fail at launch or fight the power policy."
summary: "Refuse --cpu-freq on submission. On clusters where the governor is managed centrally, user frequency requests either fail at launch or fight the power policy."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-cpu-freq-requests.lua"
download: /assets/slurm-lua/block-cpu-freq-requests.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block user --cpu-freq requests", "slurm cpu, task and node counts", "block cpu freq requests"]
related:
  - { slug: prefer-min-node-count, title: "Pack jobs onto the fewest nodes" }
  - { slug: block-spread-job, title: "Remove --spread-job from submissions" }
  - { slug: reject-small-jobs-in-large-partition, title: "Keep small jobs out of the large-job partition" }
  - { slug: strip-socket-core-constraints, title: "Remove socket and core layout constraints" }
  - { slug: block-gpu-frequency-requests, title: "Block --gpu-freq requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-cpu-freq-requests.lua](/assets/slurm-lua/block-cpu-freq-requests.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-cpu-freq-requests.lua
  Block user --cpu-freq requests

  Refuse --cpu-freq on submission. On clusters where the governor is managed
  centrally, user frequency requests either fail at launch or fight the
  power policy.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-cpu-freq-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.cpu_freq_min ~= slurm.NO_VAL or job_desc.cpu_freq_max ~= slurm.NO_VAL or
     job_desc.cpu_freq_gov ~= slurm.NO_VAL then
    return reject("--cpu-freq is managed by the site and cannot be set per job.")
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
| cpu_freq_max = 2400000 | rejected (slurm.ERROR) |
| cpu_freq_gov = 4 | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
