---
layout: script
title: "Warn about credentials in the submission environment"
seo_title: "Warn about credentials in the submission environment"
description: "Warn when well-known credential variables are present in the environment of a batch job. They are copied into the controller's job state, where they..."
summary: "Warn when well-known credential variables are present in the environment of a batch job. They are copied into the controller's job state, where they outlive the shell that set them."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: environment
category_title: "Job environment"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-secrets-in-environment.lua"
download: /assets/slurm-lua/warn-secrets-in-environment.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn about credentials in the submission environment", "slurm job environment", "warn secrets in environment"]
related:
  - { slug: default-python-unbuffered, title: "Set PYTHONUNBUFFERED for batch jobs" }
  - { slug: warn-home-mismatch, title: "Warn when HOME does not match the submitting user" }
  - { slug: default-apptainer-cache-dir, title: "Point the Apptainer cache at scratch" }
  - { slug: set-thread-library-limits, title: "Cap BLAS and MKL threads to the job's CPUs" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-secrets-in-environment.lua](/assets/slurm-lua/warn-secrets-in-environment.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-secrets-in-environment.lua
  Warn about credentials in the submission environment

  Warn when well-known credential variables are present in the environment
  of a batch job. They are copied into the controller's job state, where
  they outlive the shell that set them.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-secrets-in-environment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SENSITIVE = { "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "HF_TOKEN", "WANDB_API_KEY", "OPENAI_API_KEY" }

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env == nil then return slurm.SUCCESS end
  for _, name in ipairs(SENSITIVE) do
    if env[name] ~= nil and env[name] ~= "" then
      note("%s is set in your environment and was copied into this job. Prefer reading credentials from a protected file inside the job.", name)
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
| `SENSITIVE` | `{ "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "HF_TOKEN", "WAN…` |  |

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
| script = "#!/bin/bash\nhostname\n"; environment HF_TOKEN=hf_abc | accepted; message contains "HF_TOKEN" |
| script = "#!/bin/bash\nhostname\n"; environment PATH=/bin | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
