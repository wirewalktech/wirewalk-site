---
layout: script
title: "Reject batch scripts that contain credentials"
seo_title: "Reject batch scripts that contain credentials (job_submit.lua)"
description: "Reject scripts with what look like hard-coded keys or passwords. Batch scripts are stored by the controller and in accounting when job script storage is..."
summary: "Reject scripts with what look like hard-coded keys or passwords. Batch scripts are stored by the controller and in accounting when job script storage is on, where many people can read them."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-secrets-in-script.lua"
download: /assets/slurm-lua/block-secrets-in-script.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject batch scripts that contain credentials", "slurm batch script checks", "block secrets in script"]
related:
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
  - { slug: warn-no-launcher-in-multinode-script, title: "Warn when a multi-node script never calls srun" }
  - { slug: block-placeholder-jobs, title: "Reject jobs that only sleep to hold resources" }
  - { slug: block-crypto-miners, title: "Reject batch scripts that launch crypto miners" }
  - { slug: cli-block-scripts-from-tmp, title: "Refuse batch scripts stored in /tmp" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-secrets-in-script.lua](/assets/slurm-lua/block-secrets-in-script.lua){: .download-link} 64 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-secrets-in-script.lua
  Reject batch scripts that contain credentials

  Reject scripts with what look like hard-coded keys or passwords. Batch
  scripts are stored by the controller and in accounting when job script
  storage is on, where many people can read them.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-secrets-in-script/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SECRET_PATTERNS = {
  "AWS_SECRET_ACCESS_KEY%s*=%s*%S",
  "AKIA[A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9][A-Z0-9]",
  "%-%-%-%-%-BEGIN [A-Z ]*PRIVATE KEY",
  "[Pp][Aa][Ss][Ss][Ww][Oo][Rr][Dd]%s*=%s*['\"]?[^%s'\"$][^%s'\"]+",
  "ghp_[A-Za-z0-9]+",
}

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
  for line in script_lines(job_desc) do
    for _, pattern in ipairs(SECRET_PATTERNS) do
      if line:match(pattern) then
        return reject("Your script appears to contain a credential (%s...). Read it from a protected file instead.", line:sub(1, 24))
      end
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
| `SECRET_PATTERNS` | `table, see script` |  |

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
| script = "#!/bin/bash\nexport AWS_SECRET_ACCESS_KEY=abc12…" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\nPASSWORD='hunter2'\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\nPASSWORD=$(cat ~/.pw)\n./run\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Pattern matching finds the obvious cases only. Treat it as a seat belt, not as secret scanning.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
