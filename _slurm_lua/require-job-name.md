---
layout: script
title: "Require a meaningful job name"
seo_title: "Require a meaningful job name - Slurm job_submit.lua"
description: "Reject jobs with no name or with a throwaway name, so squeue and accounting reports show something a human can recognize."
summary: "Reject jobs with no name or with a throwaway name, so squeue and accounting reports show something a human can recognize."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-job-name.lua"
download: /assets/slurm-lua/require-job-name.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a meaningful job name", "slurm job names, comments and mail", "require job name"]
related:
  - { slug: cap-job-name-length, title: "Cap the length of job names" }
  - { slug: sanitize-job-name, title: "Replace awkward characters in job names" }
  - { slug: prefix-job-name-with-account, title: "Prefix job names with the account" }
  - { slug: strip-mail-for-large-arrays, title: "Turn off email for large job arrays" }
  - { slug: require-explicit-partition, title: "Require every job to name a partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-job-name.lua](/assets/slurm-lua/require-job-name.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-job-name.lua
  Require a meaningful job name

  Reject jobs with no name or with a throwaway name, so squeue and
  accounting reports show something a human can recognize.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-job-name/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GENERIC = { test = true, job = true, run = true, a = true, x = true, sbatch = true, wrap = true }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.name
  if name == nil or GENERIC[name:lower()] then
    return reject("Give the job a descriptive name with -J (not '%s').", name or "empty")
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
| `GENERIC` | `{ test = true, job = true, run = true, a = true, x = true, …` |  |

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
| a request with nothing set | rejected (slurm.ERROR) |
| name = "test" | rejected (slurm.ERROR) |
| name = "dft-relax-Si64" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
