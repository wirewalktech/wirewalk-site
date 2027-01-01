---
layout: script
title: "Require jobs to run from scratch or project space"
seo_title: "Require jobs to run from scratch or project space"
description: "Accept only jobs whose working directory is on one of the filesystems meant for job I/O. Keeps heavy output off home directories that are small, backed up..."
summary: "Accept only jobs whose working directory is on one of the filesystems meant for job I/O. Keeps heavy output off home directories that are small, backed up and slow."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-workdir-on-scratch.lua"
download: /assets/slurm-lua/require-workdir-on-scratch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require jobs to run from scratch or project space", "slurm output paths and working directories", "require workdir on scratch"]
related:
  - { slug: warn-output-without-jobid, title: "Warn when output file names lack the job id" }
  - { slug: require-array-index-in-output, title: "Require %a in array job output names" }
  - { slug: cap-output-path-length, title: "Cap the length of output file paths" }
  - { slug: reject-spaces-in-paths, title: "Reject working directories with spaces" }
  - { slug: account-from-workdir, title: "Derive the account from the project directory" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-workdir-on-scratch.lua](/assets/slurm-lua/require-workdir-on-scratch.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-workdir-on-scratch.lua
  Require jobs to run from scratch or project space

  Accept only jobs whose working directory is on one of the filesystems
  meant for job I/O. Keeps heavy output off home directories that are small,
  backed up and slow.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-workdir-on-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED = { "/scratch/", "/projects/" } -- filesystems intended for job I/O

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir
  if dir == nil then return slurm.SUCCESS end
  for _, prefix in ipairs(ALLOWED) do
    if dir:sub(1, #prefix) == prefix then return slurm.SUCCESS end
  end
  return reject("Run jobs from %s, not from %s.", table.concat(ALLOWED, " or "), dir)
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
| `ALLOWED` | `{ "/scratch/", "/projects/" }` | filesystems intended for job I/O |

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
| work_dir = "/home/alice/run" | rejected (slurm.ERROR) |
| work_dir = "/scratch/alice/run" | accepted |
| work_dir = "/projects/p1" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
