---
layout: script
title: "Block sbatch from inside running jobs"
seo_title: "Block sbatch from inside running jobs - Slurm job_submit.lua"
description: "Reject batch submissions made from compute nodes. Prevents fork-bomb style workflows where every job submits several more."
summary: "Reject batch submissions made from compute nodes. Prevents fork-bomb style workflows where every job submits several more."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-job-submission-from-jobs.lua"
download: /assets/slurm-lua/block-job-submission-from-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block sbatch from inside running jobs", "slurm user and group access", "block job submission from jobs"]
related:
  - { slug: deny-user-list, title: "Reject submissions from users in a deny file" }
  - { slug: allow-user-list, title: "Accept submissions only from an allow list" }
  - { slug: restrict-submit-hosts, title: "Accept jobs only from approved submit hosts" }
  - { slug: block-root-jobs, title: "Block jobs submitted as root" }
  - { slug: cli-block-sbatch-inside-job, title: "Block sbatch from inside a running job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-job-submission-from-jobs.lua](/assets/slurm-lua/block-job-submission-from-jobs.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-job-submission-from-jobs.lua
  Block sbatch from inside running jobs

  Reject batch submissions made from compute nodes. Prevents fork-bomb style
  workflows where every job submits several more.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-job-submission-from-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local COMPUTE_PATTERN = "^node%d+"
local EXEMPT = { workflow = true } -- service users whose workflow engine needs it

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  local host = job_desc.alloc_node
  if is_batch(job_desc) and host ~= nil and host:match(COMPUTE_PATTERN) and not EXEMPT[job_desc.user_name or ""] then
    return reject("Jobs cannot submit other jobs on this cluster (submitted from %s). Use dependencies or arrays from the login node.", host)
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
| `COMPUTE_PATTERN` | `"^node%d+"` |  |
| `EXEMPT` | `{ workflow = true }` | service users whose workflow engine needs it |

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
| alloc_node = "node044"; script = "#!/bin/bash\nhostname\n" | rejected (slurm.ERROR) |
| alloc_node = "login01"; script = "#!/bin/bash\nhostname\n" | accepted |
| alloc_node = "node044"; script = "#!/bin/bash\nhostname\n"; user_name = "workflow" | accepted |
| alloc_node = "node044" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
