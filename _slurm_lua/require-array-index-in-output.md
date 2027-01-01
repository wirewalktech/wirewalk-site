---
layout: script
title: "Require %a in array job output names"
seo_title: "Require %a in array job output names - Slurm job_submit.lua"
description: "Reject array jobs whose --output pattern has neither %a nor %j. All tasks would write to one file at the same time and the result is unreadable."
summary: "Reject array jobs whose --output pattern has neither %a nor %j. All tasks would write to one file at the same time and the result is unreadable."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-array-index-in-output.lua"
download: /assets/slurm-lua/require-array-index-in-output.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require %a in array job output names", "slurm output paths and working directories", "require array index in output"]
related:
  - { slug: cap-output-path-length, title: "Cap the length of output file paths" }
  - { slug: reject-spaces-in-paths, title: "Reject working directories with spaces" }
  - { slug: warn-workdir-in-home, title: "Warn when a job runs from the home directory" }
  - { slug: block-workdir-in-others-home, title: "Block jobs started from another user's home" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-array-index-in-output.lua](/assets/slurm-lua/require-array-index-in-output.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-array-index-in-output.lua
  Require %a in array job output names

  Reject array jobs whose --output pattern has neither %a nor %j. All tasks
  would write to one file at the same time and the result is unreadable.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-array-index-in-output/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXAMPLE = "logs/%x-%A_%a.out"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local out = job_desc.std_out
  if job_desc.array_inx ~= nil and out ~= nil and not (out:find("%a", 1, true) or out:find("%j", 1, true) or out:find("%J", 1, true)) then
    return reject("Array jobs need %%a (task index) in --output, for example %s", EXAMPLE)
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
| `EXAMPLE` | `"logs/%x-%A_%a.out"` |  |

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
| array_inx = "1-10"; std_out = "out.log" | rejected (slurm.ERROR) |
| array_inx = "1-10"; std_out = "out-%A_%a.log" | accepted |
| array_inx = "1-10" | accepted |
| std_out = "out.log" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
