---
layout: script
title: "Cap --tmp local disk requests"
seo_title: "Cap --tmp local disk requests - Slurm job_submit.lua"
description: "Reject --tmp values larger than the local scratch any node has. The job is otherwise accepted and can never be scheduled."
summary: "Reject --tmp values larger than the local scratch any node has. The job is otherwise accepted and can never be scheduled."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-tmp-disk-request.lua"
download: /assets/slurm-lua/cap-tmp-disk-request.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap --tmp local disk requests", "slurm memory requests", "cap tmp disk request"]
related:
  - { slug: default-tmp-disk, title: "Set a default --tmp local disk request" }
  - { slug: reject-mem-per-cpu-on-gpu-partition, title: "Require --mem-per-gpu or --mem on GPU partitions" }
  - { slug: cap-memory-per-task, title: "Cap memory per task" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
  - { slug: warn-output-on-node-local-disk, title: "Warn when job output goes to node-local disk" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-tmp-disk-request.lua](/assets/slurm-lua/cap-tmp-disk-request.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-tmp-disk-request.lua
  Cap --tmp local disk requests

  Reject --tmp values larger than the local scratch any node has. The job is
  otherwise accepted and can never be scheduled.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-tmp-disk-request/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_TMP_MB = 900000 -- largest TmpDisk value in slurm.conf, in MB

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local tmp = job_desc.pn_min_tmp_disk
  if tmp ~= slurm.NO_VAL and tmp > MAX_TMP_MB then
    return reject("--tmp=%dM is more local disk than any node has (%dM).", tmp, MAX_TMP_MB)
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
| `MAX_TMP_MB` | `900000` | largest TmpDisk value in slurm.conf, in MB |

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
| pn_min_tmp_disk = 2000000 | rejected (slurm.ERROR) |
| pn_min_tmp_disk = 100000 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
