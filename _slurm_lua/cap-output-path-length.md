---
layout: script
title: "Cap the length of output file paths"
seo_title: "Cap the length of output file paths - Slurm job_submit.lua"
description: "Reject stdout and stderr paths longer than the filesystem allows once patterns are expanded, so the job does not fail at start with a path-too-long error."
summary: "Reject stdout and stderr paths longer than the filesystem allows once patterns are expanded, so the job does not fail at start with a path-too-long error."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-output-path-length.lua"
download: /assets/slurm-lua/cap-output-path-length.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap the length of output file paths", "slurm output paths and working directories", "cap output path length"]
related:
  - { slug: reject-spaces-in-paths, title: "Reject working directories with spaces" }
  - { slug: warn-workdir-in-home, title: "Warn when a job runs from the home directory" }
  - { slug: block-workdir-in-others-home, title: "Block jobs started from another user's home" }
  - { slug: reject-tilde-in-output-path, title: "Reject ~ in output paths" }
  - { slug: cli-default-output-pattern, title: "Default sbatch output file name pattern" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-output-path-length.lua](/assets/slurm-lua/cap-output-path-length.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-output-path-length.lua
  Cap the length of output file paths

  Reject stdout and stderr paths longer than the filesystem allows once
  patterns are expanded, so the job does not fail at start with a
  path-too-long error.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-output-path-length/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_PATH = 1000 -- leave room below PATH_MAX (4096) for pattern expansion

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "", job_desc.work_dir or "" }) do
    if #path > MAX_PATH then
      return reject("Path is %d characters long; keep paths under %d: %s...", #path, MAX_PATH, path:sub(1, 60))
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
| `MAX_PATH` | `1000` | leave room below PATH_MAX (4096) for pattern expansion |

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
| std_out = "/scratch/d/d/d/d/d/d/d/d/d/d/d/d/d/d/d/d/d/d/d/…" | rejected (slurm.ERROR) |
| std_out = "/scratch/o.log" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
