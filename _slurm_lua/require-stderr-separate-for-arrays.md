---
layout: script
title: "Keep array stderr in per-task files"
seo_title: "Keep array stderr in per-task files - Slurm job_submit.lua"
description: "Reject array jobs that set --error without a task index pattern while stdout has one. Errors from all tasks would be mixed into a single file."
summary: "Reject array jobs that set --error without a task index pattern while stdout has one. Errors from all tasks would be mixed into a single file."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-stderr-separate-for-arrays.lua"
download: /assets/slurm-lua/require-stderr-separate-for-arrays.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua keep array stderr in per-task files", "slurm output paths and working directories", "require stderr separate for arrays"]
related:
  - { slug: block-output-prefixes, title: "Block job output on forbidden filesystems" }
  - { slug: block-workdir-prefixes, title: "Block jobs started from forbidden directories" }
  - { slug: require-workdir-on-scratch, title: "Require jobs to run from scratch or project space" }
  - { slug: warn-output-without-jobid, title: "Warn when output file names lack the job id" }
  - { slug: taskepilog-clean-task-files, title: "Remove per-task temporary files after each task" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-stderr-separate-for-arrays.lua](/assets/slurm-lua/require-stderr-separate-for-arrays.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-stderr-separate-for-arrays.lua
  Keep array stderr in per-task files

  Reject array jobs that set --error without a task index pattern while
  stdout has one. Errors from all tasks would be mixed into a single file.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-stderr-separate-for-arrays/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local err = job_desc.std_err
  if job_desc.array_inx ~= nil and err ~= nil and not (err:find("%a", 1, true) or err:find("%j", 1, true)) then
    return reject("--error=%s would mix errors from every array task. Add %%a or %%j to the name.", err)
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
| array_inx = "1-5"; std_err = "err.log" | rejected (slurm.ERROR) |
| array_inx = "1-5"; std_err = "err-%a.log" | accepted |
| std_err = "err.log" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
