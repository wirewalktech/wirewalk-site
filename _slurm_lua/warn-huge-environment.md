---
layout: script
title: "Warn about very large submission environments"
seo_title: "Warn about very large submission environments (job_submit.lua)"
description: "Flag batch jobs submitted with an unusually large environment. The whole environment is stored with the job, and megabyte-sized ones slow the controller..."
summary: "Flag batch jobs submitted with an unusually large environment. The whole environment is stored with the job, and megabyte-sized ones slow the controller and hit message size limits."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: environment
category_title: "Job environment"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-huge-environment.lua"
download: /assets/slurm-lua/warn-huge-environment.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn about very large submission environments", "slurm job environment", "warn huge environment"]
related:
  - { slug: warn-deprecated-modules, title: "Warn when deprecated modules are loaded at submit" }
  - { slug: warn-secrets-in-environment, title: "Warn about credentials in the submission environment" }
  - { slug: default-python-unbuffered, title: "Set PYTHONUNBUFFERED for batch jobs" }
  - { slug: warn-home-mismatch, title: "Warn when HOME does not match the submitting user" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-huge-environment.lua](/assets/slurm-lua/warn-huge-environment.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-huge-environment.lua
  Warn about very large submission environments

  Flag batch jobs submitted with an unusually large environment. The whole
  environment is stored with the job, and megabyte-sized ones slow the
  controller and hit message size limits.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-huge-environment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_MODULES = 40
local MAX_PATH_LENGTH = 8000

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.environment == nil then return slurm.SUCCESS end
  local script = job_desc.script or ""
  local count = 0
  for _ in script:gmatch("\n") do count = count + 1 end
  local env = job_desc.environment
  local modules = env.LOADEDMODULES or ""
  local loaded = 0
  for _ in modules:gmatch("[^:]+") do loaded = loaded + 1 end
  if loaded > MAX_MODULES or #(env.PATH or "") > MAX_PATH_LENGTH then
    note("Your environment is very large (%d modules loaded, PATH %d characters). Consider 'module purge' and loading what you need in the script.",
         loaded, #(env.PATH or ""))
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
| `MAX_MODULES` | `40` |  |
| `MAX_PATH_LENGTH` | `8000` |  |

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
| script = "#!/bin/bash\nhostname\n"; environment LOADEDMODULES=m0/1:m1/1:m2/1:m3/1:m4/1:m5/1… | accepted; message contains "very large" |
| script = "#!/bin/bash\nhostname\n"; environment PATH=/bin, LOADEDMODULES=gcc/13 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The Lua interface cannot iterate over the environment, so the script samples PATH and LOADEDMODULES as indicators.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
