---
layout: script
title: "Warn when deprecated modules are loaded at submit"
seo_title: "Warn when deprecated modules are loaded at submit"
description: "Check the modules loaded in the submitting shell against a list of deprecated ones and tell the user what to move to, before the old module is removed."
summary: "Check the modules loaded in the submitting shell against a list of deprecated ones and tell the user what to move to, before the old module is removed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: environment
category_title: "Job environment"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-deprecated-modules.lua"
download: /assets/slurm-lua/warn-deprecated-modules.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when deprecated modules are loaded at submit", "slurm job environment", "warn deprecated modules"]
related:
  - { slug: warn-secrets-in-environment, title: "Warn about credentials in the submission environment" }
  - { slug: default-python-unbuffered, title: "Set PYTHONUNBUFFERED for batch jobs" }
  - { slug: warn-home-mismatch, title: "Warn when HOME does not match the submitting user" }
  - { slug: default-apptainer-cache-dir, title: "Point the Apptainer cache at scratch" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-deprecated-modules.lua](/assets/slurm-lua/warn-deprecated-modules.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-deprecated-modules.lua
  Warn when deprecated modules are loaded at submit

  Check the modules loaded in the submitting shell against a list of
  deprecated ones and tell the user what to move to, before the old module
  is removed.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-deprecated-modules/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEPRECATED = { ["openmpi/3.1"] = "openmpi/5.0", ["gcc/8.5"] = "gcc/13.2" } -- old -> replacement

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  local loaded = env and env.LOADEDMODULES
  if loaded == nil then return slurm.SUCCESS end
  for module in loaded:gmatch("[^:]+") do
    local replacement = DEPRECATED[module]
    if replacement then
      note("Module %s is deprecated and will be removed. Switch to %s.", module, replacement)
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
| `DEPRECATED` | `{ ["openmpi/3.1"] = "openmpi/5.0", ["gcc/8.5"] = "gcc/13.2"…` | old -> replacement |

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
| script = "#!/bin/bash\nhostname\n"; environment LOADEDMODULES=gcc/8.5:openmpi/5.0 | accepted; message contains "gcc/13.2" |
| script = "#!/bin/bash\nhostname\n"; environment LOADEDMODULES=gcc/13.2 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
