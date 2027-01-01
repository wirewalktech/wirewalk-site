---
layout: script
title: "Warn when a job is submitted from conda base"
seo_title: "Warn when a job is submitted from conda base (job_submit.lua)"
description: "Tell users who submit with the conda base environment active that it will be inherited by the job, which commonly shadows site MPI and compiler modules."
summary: "Tell users who submit with the conda base environment active that it will be inherited by the job, which commonly shadows site MPI and compiler modules."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: environment
category_title: "Job environment"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-conda-base-env.lua"
download: /assets/slurm-lua/warn-conda-base-env.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when a job is submitted from conda base", "slurm job environment", "warn conda base env"]
related:
  - { slug: inject-site-environment, title: "Add site variables to every batch job" }
  - { slug: warn-huge-environment, title: "Warn about very large submission environments" }
  - { slug: warn-deprecated-modules, title: "Warn when deprecated modules are loaded at submit" }
  - { slug: warn-secrets-in-environment, title: "Warn about credentials in the submission environment" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-conda-base-env.lua](/assets/slurm-lua/warn-conda-base-env.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-conda-base-env.lua
  Warn when a job is submitted from conda base

  Tell users who submit with the conda base environment active that it will
  be inherited by the job, which commonly shadows site MPI and compiler
  modules.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-conda-base-env/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env ~= nil and env.CONDA_DEFAULT_ENV == "base" then
    note("You submitted with conda 'base' active. The job inherits it and it can override site modules. Activate the environment you need inside the script.")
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
| script = "#!/bin/bash\nhostname\n"; environment CONDA_DEFAULT_ENV=base | accepted; message contains "conda" |
| script = "#!/bin/bash\nhostname\n"; environment CONDA_DEFAULT_ENV=proj | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
