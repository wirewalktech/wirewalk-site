---
layout: script
title: "Warn about hard-coded /tmp paths in scripts"
seo_title: "Warn about hard-coded /tmp paths in scripts (job_submit.lua)"
description: "Point out scripts that write to /tmp directly on clusters where each job gets its own scratch directory in TMPDIR."
summary: "Point out scripts that write to /tmp directly on clusters where each job gets its own scratch directory in TMPDIR. Shared /tmp fills up and takes the node down with it."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-hardcoded-tmp.lua"
download: /assets/slurm-lua/warn-hardcoded-tmp.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn about hard-coded /tmp paths in scripts", "slurm batch script checks", "warn hardcoded tmp"]
related:
  - { slug: warn-self-resubmitting-scripts, title: "Flag batch scripts that resubmit themselves" }
  - { slug: warn-unlimited-core-dumps, title: "Warn when scripts enable unlimited core dumps" }
  - { slug: suggest-set-e, title: "Suggest error handling in multi-step scripts" }
  - { slug: block-login-node-paths, title: "Reject scripts that use login-node-only paths" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-hardcoded-tmp.lua](/assets/slurm-lua/warn-hardcoded-tmp.lua){: .download-link} 53 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-hardcoded-tmp.lua
  Warn about hard-coded /tmp paths in scripts

  Point out scripts that write to /tmp directly on clusters where each job
  gets its own scratch directory in TMPDIR. Shared /tmp fills up and takes
  the node down with it.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-hardcoded-tmp/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

-- Iterate over the lines of the batch script.
local function script_lines(job_desc)
  return string.gmatch(job_desc.script or "", "[^\r\n]+")
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and (line:match("[%s=>\"']/tmp/") or line:match("^/tmp/")) then
      note("Your script uses /tmp directly. Use $TMPDIR, which is private to the job and cleaned up afterwards.")
      break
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
| script = "#!/bin/bash\ncp data /tmp/work\n" | accepted; message contains "TMPDIR" |
| script = "#!/bin/bash\ncp data $TMPDIR/work\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
