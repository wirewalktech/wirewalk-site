---
layout: script
title: "Flag batch scripts that resubmit themselves"
seo_title: "Flag batch scripts that resubmit themselves (job_submit.lua)"
description: "Note in the controller log, and remind the user, when a script calls sbatch on itself. Chains without a stop condition are the usual source of runaway..."
summary: "Note in the controller log, and remind the user, when a script calls sbatch on itself. Chains without a stop condition are the usual source of runaway submission loops."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-self-resubmitting-scripts.lua"
download: /assets/slurm-lua/warn-self-resubmitting-scripts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua flag batch scripts that resubmit themselves", "slurm batch script checks", "warn self resubmitting scripts"]
related:
  - { slug: warn-unlimited-core-dumps, title: "Warn when scripts enable unlimited core dumps" }
  - { slug: suggest-set-e, title: "Suggest error handling in multi-step scripts" }
  - { slug: block-login-node-paths, title: "Reject scripts that use login-node-only paths" }
  - { slug: require-shebang, title: "Require a shebang line in batch scripts" }
  - { slug: cli-block-scripts-from-tmp, title: "Refuse batch scripts stored in /tmp" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-self-resubmitting-scripts.lua](/assets/slurm-lua/warn-self-resubmitting-scripts.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-self-resubmitting-scripts.lua
  Flag batch scripts that resubmit themselves

  Note in the controller log, and remind the user, when a script calls
  sbatch on itself. Chains without a stop condition are the usual source of
  runaway submission loops.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-self-resubmitting-scripts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Line in the slurmctld log.
local function info(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local s = job_desc.script
  if s:match("sbatch[^\n]*%$0") or s:match("sbatch[^\n]*%${?BASH_SOURCE") or s:match("sbatch[^\n]*%$SLURM_JOB_NAME") then
    note("This script resubmits itself. Make sure it has a stop condition; runaway chains will be cancelled.")
    info("job_submit: self-resubmitting script from user %s", tostring(job_desc.user_name))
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
| script = "#!/bin/bash\n./step\nsbatch $0\n" | accepted; message contains "stop condition" |
| script = "#!/bin/bash\n./step\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
