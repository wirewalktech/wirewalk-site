---
layout: script
title: "Block user changes to accounting sample rates"
seo_title: "Block user changes to accounting sample rates (job_submit.lua)"
description: "Reject --acctg-freq. Per-job sampling intervals can turn off energy and filesystem profiling, or make it so frequent that it perturbs the node."
summary: "Reject --acctg-freq. Per-job sampling intervals can turn off energy and filesystem profiling, or make it so frequent that it perturbs the node."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-acctg-freq.lua"
download: /assets/slurm-lua/block-acctg-freq.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block user changes to accounting sample rates", "slurm containers, burst buffers and special flags", "block acctg freq"]
related:
  - { slug: cap-het-job-components, title: "Limit the number of heterogeneous job components" }
  - { slug: block-mcs-label, title: "Block user-supplied MCS labels" }
  - { slug: block-reboot-flag, title: "Block --reboot for ordinary users" }
  - { slug: restrict-container-paths, title: "Allow OCI container bundles only from approved paths" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-acctg-freq.lua](/assets/slurm-lua/block-acctg-freq.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-acctg-freq.lua
  Block user changes to accounting sample rates

  Reject --acctg-freq. Per-job sampling intervals can turn off energy and
  filesystem profiling, or make it so frequent that it perturbs the node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-acctg-freq/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.acctg_freq ~= nil then
    return reject("--acctg-freq is set by the site and cannot be changed per job.")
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
| acctg_freq = "task=1" | rejected (slurm.ERROR) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
