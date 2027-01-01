---
layout: script
title: "Warn when HOME does not match the submitting user"
seo_title: "Warn when HOME does not match the submitting user"
description: "Flag batch jobs whose HOME variable points at another user's home directory, the usual sign of a submission made through su or sudo without a clean..."
summary: "Flag batch jobs whose HOME variable points at another user's home directory, the usual sign of a submission made through su or sudo without a clean environment."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: environment
category_title: "Job environment"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-home-mismatch.lua"
download: /assets/slurm-lua/warn-home-mismatch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when home does not match the submitting user", "slurm job environment", "warn home mismatch"]
related:
  - { slug: default-apptainer-cache-dir, title: "Point the Apptainer cache at scratch" }
  - { slug: set-thread-library-limits, title: "Cap BLAS and MKL threads to the job's CPUs" }
  - { slug: block-ld-preload, title: "Reject batch jobs submitted with LD_PRELOAD set" }
  - { slug: default-omp-num-threads, title: "Set OMP_NUM_THREADS from --cpus-per-task" }
  - { slug: warn-workdir-in-home, title: "Warn when a job runs from the home directory" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-home-mismatch.lua](/assets/slurm-lua/warn-home-mismatch.lua){: .download-link} 42 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-home-mismatch.lua
  Warn when HOME does not match the submitting user

  Flag batch jobs whose HOME variable points at another user's home
  directory, the usual sign of a submission made through su or sudo without
  a clean environment.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-home-mismatch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env, user = job_desc.environment, job_desc.user_name
  if env == nil or user == nil or env.HOME == nil then return slurm.SUCCESS end
  local owner = env.HOME:match("^/home/([^/]+)")
  if owner and owner ~= user then
    note("HOME is %s but the job runs as %s. Submit from a clean login shell (su - %s) to avoid permission errors.", env.HOME, user, user)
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
| script = "#!/bin/bash\nhostname\n"; user_name = "alice"; environment HOME=/home/bob | accepted; message contains "clean login shell" |
| script = "#!/bin/bash\nhostname\n"; user_name = "alice"; environment HOME=/home/alice | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
