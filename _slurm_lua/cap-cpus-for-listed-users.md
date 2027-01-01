---
layout: script
title: "Apply per-user CPU caps from a table"
seo_title: "Apply per-user CPU caps from a table - Slurm job_submit.lua"
description: "Limit CPUs per job for individual users named in a table. A quick fix while an association limit is being arranged, or for sites without accounting..."
summary: "Limit CPUs per job for individual users named in a table. A quick fix while an association limit is being arranged, or for sites without accounting enforcement."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-cpus-for-listed-users.lua"
download: /assets/slurm-lua/cap-cpus-for-listed-users.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua apply per-user cpu caps from a table", "slurm user and group access", "cap cpus for listed users"]
related:
  - { slug: block-job-submission-from-jobs, title: "Block sbatch from inside running jobs" }
  - { slug: deny-user-list, title: "Reject submissions from users in a deny file" }
  - { slug: allow-user-list, title: "Accept submissions only from an allow list" }
  - { slug: restrict-submit-hosts, title: "Accept jobs only from approved submit hosts" }
  - { slug: cap-time-by-partition-table, title: "Apply per-partition time caps from a table" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-cpus-for-listed-users.lua](/assets/slurm-lua/cap-cpus-for-listed-users.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-cpus-for-listed-users.lua
  Apply per-user CPU caps from a table

  Limit CPUs per job for individual users named in a table. A quick fix
  while an association limit is being arranged, or for sites without
  accounting enforcement.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-cpus-for-listed-users/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CAPS = { bob = 16, carol = 64 } -- user name -> CPUs per job

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

local function check(job_desc, part_list, uid, job_rec)
  local cap = CAPS[job_desc.user_name or ""]
  if cap and cpu_count(job_desc) > cap then
    return reject("Your jobs are currently limited to %d CPUs each.", cap)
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
| `CAPS` | `{ bob = 16, carol = 64 }` | user name -> CPUs per job |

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
| user_name = "bob"; num_tasks = 32 | rejected (slurm.ERROR) |
| user_name = "bob"; num_tasks = 16 | accepted |
| user_name = "alice"; num_tasks = 999 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
