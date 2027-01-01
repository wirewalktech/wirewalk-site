---
layout: script
title: "Warn when a multi-node script never calls srun"
seo_title: "Warn when a multi-node script never calls srun"
description: "Flag multi-node batch jobs whose script contains no srun, mpirun or mpiexec. Without a launcher the script runs on the first node only and the rest sit idle."
summary: "Flag multi-node batch jobs whose script contains no srun, mpirun or mpiexec. Without a launcher the script runs on the first node only and the rest sit idle."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-no-launcher-in-multinode-script.lua"
download: /assets/slurm-lua/warn-no-launcher-in-multinode-script.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when a multi-node script never calls srun", "slurm batch script checks", "warn no launcher in multinode script"]
related:
  - { slug: block-placeholder-jobs, title: "Reject jobs that only sleep to hold resources" }
  - { slug: block-crypto-miners, title: "Reject batch scripts that launch crypto miners" }
  - { slug: block-sbatch-wrap, title: "Block sbatch --wrap submissions" }
  - { slug: warn-hardcoded-tmp, title: "Warn about hard-coded /tmp paths in scripts" }
  - { slug: warn-one-task-many-nodes, title: "Warn about multi-node jobs with a single task" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-no-launcher-in-multinode-script.lua](/assets/slurm-lua/warn-no-launcher-in-multinode-script.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-no-launcher-in-multinode-script.lua
  Warn when a multi-node script never calls srun

  Flag multi-node batch jobs whose script contains no srun, mpirun or
  mpiexec. Without a launcher the script runs on the first node only and the
  rest sit idle.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-no-launcher-in-multinode-script/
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

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) or node_count(job_desc) < 2 then return slurm.SUCCESS end
  local s = job_desc.script
  if not (s:find("srun", 1, true) or s:find("mpirun", 1, true) or s:find("mpiexec", 1, true)) then
    note("This job asks for %d nodes but the script never calls srun or mpirun, so only the first node will do any work.",
         node_count(job_desc))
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
| script = "#!/bin/bash\n./a.out\n"; min_nodes = 4 | accepted; message contains "first node" |
| script = "#!/bin/bash\nsrun ./a.out\n"; min_nodes = 4 | accepted |
| script = "#!/bin/bash\n./a.out\n" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
