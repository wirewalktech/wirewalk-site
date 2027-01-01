---
layout: script
title: "Reject --exclusive on interactive jobs"
seo_title: "Reject --exclusive on interactive jobs - Slurm job_submit.lua"
description: "Refuse --exclusive for salloc and srun sessions. A whole node held by an idle shell is the most expensive way to read a man page."
summary: "Refuse --exclusive for salloc and srun sessions. A whole node held by an idle shell is the most expensive way to read a man page."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-interactive-exclusive.lua"
download: /assets/slurm-lua/block-interactive-exclusive.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject --exclusive on interactive jobs", "slurm interactive jobs", "block interactive exclusive"]
related:
  - { slug: require-interactive-time, title: "Require a time limit on interactive jobs" }
  - { slug: cap-interactive-memory, title: "Cap memory for interactive jobs" }
  - { slug: interactive-no-requeue, title: "Turn off requeue for interactive jobs" }
  - { slug: block-interactive-from-compute-nodes, title: "Block nested allocations from compute nodes" }
  - { slug: cli-block-exclusive-interactive, title: "Reject --exclusive on interactive commands" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-interactive-exclusive.lua](/assets/slurm-lua/block-interactive-exclusive.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-interactive-exclusive.lua
  Reject --exclusive on interactive jobs

  Refuse --exclusive for salloc and srun sessions. A whole node held by an
  idle shell is the most expensive way to read a man page.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-interactive-exclusive/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) and job_desc.shared == slurm.JOB_SHARED_NONE then
    return reject("--exclusive is not available for interactive sessions.")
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
| shared = 0 | rejected (slurm.ERROR) |
| shared = 0; script = "#!/bin/bash\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
