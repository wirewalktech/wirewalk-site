---
layout: script
title: "Reject scripts that only have #PBS directives"
seo_title: "Reject scripts that only have #PBS directives (job_submit.lua)"
description: "Reject scripts carrying #PBS directives and no #SBATCH ones. Slurm's partial PBS compatibility accepts them but drops the options it does not understand..."
summary: "Reject scripts carrying #PBS directives and no #SBATCH ones. Slurm's partial PBS compatibility accepts them but drops the options it does not understand, with surprising results."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-pbs-only-scripts.lua"
download: /assets/slurm-lua/reject-pbs-only-scripts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject scripts that only have #pbs directives", "slurm batch script checks", "reject pbs only scripts"]
related:
  - { slug: inject-script-preamble, title: "Insert a site preamble into every batch script" }
  - { slug: block-secrets-in-script, title: "Reject batch scripts that contain credentials" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
  - { slug: warn-no-launcher-in-multinode-script, title: "Warn when a multi-node script never calls srun" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-pbs-only-scripts.lua](/assets/slurm-lua/reject-pbs-only-scripts.lua){: .download-link} 59 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-pbs-only-scripts.lua
  Reject scripts that only have #PBS directives

  Reject scripts carrying #PBS directives and no #SBATCH ones. Slurm's
  partial PBS compatibility accepts them but drops the options it does not
  understand, with surprising results.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-pbs-only-scripts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HELP_URL = "https://slurm.schedmd.com/rosetta.html"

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
  local pbs, sbatch = false, false
  for line in script_lines(job_desc) do
    if line:match("^#PBS%s") then pbs = true end
    if line:match("^#SBATCH%s") then sbatch = true end
  end
  if pbs and not sbatch then
    return reject("This is a PBS script. Convert the #PBS lines to #SBATCH; see %s", HELP_URL)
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
| `HELP_URL` | `"https://slurm.schedmd.com/rosetta.html"` |  |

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
| script = "#!/bin/bash\n#PBS -l nodes=2\n./a\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\n#PBS -l x\n#SBATCH -N 2\n./a\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
