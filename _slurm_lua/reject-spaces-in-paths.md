---
layout: script
title: "Reject working directories with spaces"
seo_title: "Reject working directories with spaces - Slurm job_submit.lua"
description: "Reject jobs whose working directory or output path contains spaces. Many HPC build systems and launch wrappers break on them in ways that are painful to..."
summary: "Reject jobs whose working directory or output path contains spaces. Many HPC build systems and launch wrappers break on them in ways that are painful to track down."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-spaces-in-paths.lua"
download: /assets/slurm-lua/reject-spaces-in-paths.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject working directories with spaces", "slurm output paths and working directories", "reject spaces in paths"]
related:
  - { slug: warn-workdir-in-home, title: "Warn when a job runs from the home directory" }
  - { slug: block-workdir-in-others-home, title: "Block jobs started from another user's home" }
  - { slug: reject-tilde-in-output-path, title: "Reject ~ in output paths" }
  - { slug: reject-shell-variables-in-output-path, title: "Reject shell variables in #SBATCH output paths" }
  - { slug: defer-large-jobs-to-night, title: "Start large jobs only outside working hours" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-spaces-in-paths.lua](/assets/slurm-lua/reject-spaces-in-paths.lua){: .download-link} 42 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-spaces-in-paths.lua
  Reject working directories with spaces

  Reject jobs whose working directory or output path contains spaces. Many
  HPC build systems and launch wrappers break on them in ways that are
  painful to track down.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-spaces-in-paths/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for label, path in pairs({ ["working directory"] = job_desc.work_dir, ["--output"] = job_desc.std_out, ["--error"] = job_desc.std_err }) do
    if path ~= nil and path:find(" ", 1, true) then
      return reject("The %s contains a space ('%s'). Rename it; spaces break many HPC tools.", label, path)
    end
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
| work_dir = "/home/alice/My Project" | rejected (slurm.ERROR) |
| std_out = "my log.txt" | rejected (slurm.ERROR) |
| work_dir = "/home/alice/proj" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
