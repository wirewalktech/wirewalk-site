---
layout: script
title: "Reject jobs that only sleep to hold resources"
seo_title: "Reject jobs that only sleep to hold resources (job_submit.lua)"
description: "Reject batch scripts whose only real command is a long sleep or an endless loop. They are used to hold nodes for later ssh access and waste the allocation."
summary: "Reject batch scripts whose only real command is a long sleep or an endless loop. They are used to hold nodes for later ssh access and waste the allocation."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-placeholder-jobs.lua"
download: /assets/slurm-lua/block-placeholder-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject jobs that only sleep to hold resources", "slurm batch script checks", "block placeholder jobs"]
related:
  - { slug: block-crypto-miners, title: "Reject batch scripts that launch crypto miners" }
  - { slug: block-sbatch-wrap, title: "Block sbatch --wrap submissions" }
  - { slug: warn-hardcoded-tmp, title: "Warn about hard-coded /tmp paths in scripts" }
  - { slug: warn-self-resubmitting-scripts, title: "Flag batch scripts that resubmit themselves" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-placeholder-jobs.lua](/assets/slurm-lua/block-placeholder-jobs.lua){: .download-link} 64 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-placeholder-jobs.lua
  Reject jobs that only sleep to hold resources

  Reject batch scripts whose only real command is a long sleep or an endless
  loop. They are used to hold nodes for later ssh access and waste the
  allocation.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-placeholder-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_COMMANDS = 3 -- scripts this short that contain a sleeper are rejected

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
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
  local commands, sleeper = 0, false
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") and line:match("%S") then
      commands = commands + 1
      if line:match("^%s*sleep%s+inf") or line:match("^%s*sleep%s+%d%d%d%d%d") or
         line:match("^%s*while%s+true") or line:match("^%s*tail%s+%-f%s+/dev/null") then
        sleeper = true
      end
    end
  end
  if sleeper and commands <= MAX_COMMANDS then
    return reject("Jobs that only wait (sleep, endless loops) are not allowed. Use salloc for interactive access.")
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
| `MAX_COMMANDS` | `3` | scripts this short that contain a sleeper are rejected |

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
| script = "#!/bin/bash\nsleep infinity\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\nhostname\nsleep 999999\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\n./a\n./b\n./c\nsleep 100000\n" | accepted |
| script = "#!/bin/bash\nsleep 30\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
