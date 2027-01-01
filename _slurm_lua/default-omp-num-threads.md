---
layout: script
title: "Set OMP_NUM_THREADS from --cpus-per-task"
seo_title: "Set OMP_NUM_THREADS from --cpus-per-task (job_submit.lua)"
description: "Set OMP_NUM_THREADS in the batch environment to the job's CPUs per task when the user has not set it."
summary: "Set OMP_NUM_THREADS in the batch environment to the job's CPUs per task when the user has not set it. Threaded codes otherwise start one thread per core on the node and oversubscribe."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: environment
category_title: "Job environment"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-omp-num-threads.lua"
download: /assets/slurm-lua/default-omp-num-threads.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set omp_num_threads from --cpus-per-task", "slurm job environment", "default omp num threads"]
related:
  - { slug: warn-conda-base-env, title: "Warn when a job is submitted from conda base" }
  - { slug: inject-site-environment, title: "Add site variables to every batch job" }
  - { slug: warn-huge-environment, title: "Warn about very large submission environments" }
  - { slug: warn-deprecated-modules, title: "Warn when deprecated modules are loaded at submit" }
  - { slug: convert-mem-per-cpu-to-cpus, title: "Raise CPUs per task to cover a large --mem-per-cpu" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-omp-num-threads.lua](/assets/slurm-lua/default-omp-num-threads.lua){: .download-link} 36 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-omp-num-threads.lua
  Set OMP_NUM_THREADS from --cpus-per-task

  Set OMP_NUM_THREADS in the batch environment to the job's CPUs per task
  when the user has not set it. Threaded codes otherwise start one thread
  per core on the node and oversubscribe.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-omp-num-threads/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env == nil or env.OMP_NUM_THREADS ~= nil then return slurm.SUCCESS end
  local cpt = job_desc.cpus_per_task
  if cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  env.OMP_NUM_THREADS = string.format("%d", cpt)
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
| script = "#!/bin/bash\nhostname\n"; environment PATH=/bin; cpus_per_task = 8 | accepted; environment OMP_NUM_THREADS=8 |
| script = "#!/bin/bash\nhostname\n"; environment PATH=/bin | accepted; environment OMP_NUM_THREADS=1 |
| script = "#!/bin/bash\nhostname\n"; environment OMP_NUM_THREADS=4; cpus_per_task = 8 | accepted; environment OMP_NUM_THREADS=4 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A script that sets the variable itself still wins, which is what you want.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
