---
layout: script
title: "Warn when output file names lack the job id"
seo_title: "Warn when output file names lack the job id (job_submit.lua)"
description: "Remind users who set --output without %j that every run will overwrite the same file, which loses the log of the run they later need to debug."
summary: "Remind users who set --output without %j that every run will overwrite the same file, which loses the log of the run they later need to debug."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-output-without-jobid.lua"
download: /assets/slurm-lua/warn-output-without-jobid.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when output file names lack the job id", "slurm output paths and working directories", "warn output without jobid"]
related:
  - { slug: require-array-index-in-output, title: "Require %a in array job output names" }
  - { slug: cap-output-path-length, title: "Cap the length of output file paths" }
  - { slug: reject-spaces-in-paths, title: "Reject working directories with spaces" }
  - { slug: warn-workdir-in-home, title: "Warn when a job runs from the home directory" }
  - { slug: cli-default-output-pattern, title: "Default sbatch output file name pattern" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-output-without-jobid.lua](/assets/slurm-lua/warn-output-without-jobid.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-output-without-jobid.lua
  Warn when output file names lack the job id

  Remind users who set --output without %j that every run will overwrite the
  same file, which loses the log of the run they later need to debug.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-output-without-jobid/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local out = job_desc.std_out
  if out ~= nil and job_desc.array_inx == nil and not (out:find("%j", 1, true) or out:find("%J", 1, true) or out:find("%A", 1, true)) then
    note("--output=%s has no %%j in it, so each run overwrites the previous log. Example: myjob-%%j.out", out)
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
| std_out = "run.log" | accepted; message contains "overwrites" |
| std_out = "run-%j.log" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
