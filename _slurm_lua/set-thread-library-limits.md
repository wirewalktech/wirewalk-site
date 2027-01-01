---
layout: script
title: "Cap BLAS and MKL threads to the job's CPUs"
seo_title: "Cap BLAS and MKL threads to the job's CPUs (job_submit.lua)"
description: "Set MKL_NUM_THREADS, OPENBLAS_NUM_THREADS and NUMEXPR_NUM_THREADS to the CPUs per task when they are unset."
summary: "Set MKL_NUM_THREADS, OPENBLAS_NUM_THREADS and NUMEXPR_NUM_THREADS to the CPUs per task when they are unset. NumPy and R jobs otherwise spawn a thread for every core on the node."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: environment
category_title: "Job environment"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "set-thread-library-limits.lua"
download: /assets/slurm-lua/set-thread-library-limits.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap blas and mkl threads to the job's cpus", "slurm job environment", "set thread library limits"]
related:
  - { slug: block-ld-preload, title: "Reject batch jobs submitted with LD_PRELOAD set" }
  - { slug: default-omp-num-threads, title: "Set OMP_NUM_THREADS from --cpus-per-task" }
  - { slug: warn-conda-base-env, title: "Warn when a job is submitted from conda base" }
  - { slug: inject-site-environment, title: "Add site variables to every batch job" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download set-thread-library-limits.lua](/assets/slurm-lua/set-thread-library-limits.lua){: .download-link} 42 lines, Lua 5.1 to 5.4.

```lua
--[[
  set-thread-library-limits.lua
  Cap BLAS and MKL threads to the job's CPUs

  Set MKL_NUM_THREADS, OPENBLAS_NUM_THREADS and NUMEXPR_NUM_THREADS to the
  CPUs per task when they are unset. NumPy and R jobs otherwise spawn a
  thread for every core on the node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/set-thread-library-limits/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local VARS = { "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS" }

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env == nil then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  local value = string.format("%d", cpt)
  for _, name in ipairs(VARS) do
    if env[name] == nil then env[name] = value end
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
| `VARS` | `{ "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_T…` |  |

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
| script = "#!/bin/bash\nhostname\n"; environment PATH=/bin; cpus_per_task = 4 | accepted; environment MKL_NUM_THREADS=4, OPENBLAS_NUM_THREADS=4 |
| script = "#!/bin/bash\nhostname\n"; environment MKL_NUM_THREADS=2 | accepted; environment MKL_NUM_THREADS=2, OPENBLAS_NUM_THREADS=1 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
