---
layout: script
title: "Block jobs started from forbidden directories"
seo_title: "Block jobs started from forbidden directories (job_submit.lua)"
description: "Reject jobs whose working directory is under a path that compute nodes do not share or must not write to, such as /tmp or /root on the login node."
summary: "Reject jobs whose working directory is under a path that compute nodes do not share or must not write to, such as /tmp or /root on the login node."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-workdir-prefixes.lua"
download: /assets/slurm-lua/block-workdir-prefixes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block jobs started from forbidden directories", "slurm output paths and working directories", "block workdir prefixes"]
related:
  - { slug: require-workdir-on-scratch, title: "Require jobs to run from scratch or project space" }
  - { slug: warn-output-without-jobid, title: "Warn when output file names lack the job id" }
  - { slug: require-array-index-in-output, title: "Require %a in array job output names" }
  - { slug: cap-output-path-length, title: "Cap the length of output file paths" }
  - { slug: cli-warn-no-output-dir, title: "Remind users that output directories are not created" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-workdir-prefixes.lua](/assets/slurm-lua/block-workdir-prefixes.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-workdir-prefixes.lua
  Block jobs started from forbidden directories

  Reject jobs whose working directory is under a path that compute nodes do
  not share or must not write to, such as /tmp or /root on the login node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-workdir-prefixes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FORBIDDEN = { "/tmp", "/root", "/var/tmp", "/dev/shm" }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir or ""
  for _, prefix in ipairs(FORBIDDEN) do
    if dir == prefix or dir:sub(1, #prefix + 1) == prefix .. "/" then
      return reject("Jobs cannot run from %s. cd to your project or scratch directory and resubmit.", dir)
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

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `FORBIDDEN` | `{ "/tmp", "/root", "/var/tmp", "/dev/shm" }` |  |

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
| work_dir = "/tmp/build" | rejected (slurm.ERROR) |
| work_dir = "/tmp" | rejected (slurm.ERROR) |
| work_dir = "/tmpfiles/x" | accepted |
| work_dir = "/scratch/alice" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
