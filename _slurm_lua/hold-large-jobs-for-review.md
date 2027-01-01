---
layout: script
title: "Hold very large jobs for administrator review"
seo_title: "Hold very large jobs for administrator review (job_submit.lua)"
description: "Accept jobs above a size threshold but submit them held, and tell the user. An administrator looks at the request and releases it with scontrol release."
summary: "Accept jobs above a size threshold but submit them held, and tell the user. An administrator looks at the request and releases it with scontrol release."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "hold-large-jobs-for-review.lua"
download: /assets/slurm-lua/hold-large-jobs-for-review.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua hold very large jobs for administrator review", "slurm priority, nice and holds", "hold large jobs for review"]
related:
  - { slug: block-user-priority-option, title: "Ignore user-supplied --priority values" }
  - { slug: nice-by-time-limit, title: "Scale nice value with requested walltime" }
  - { slug: site-factor-from-qos-priority, title: "Copy QOS priority into the site factor" }
  - { slug: site-factor-debug-partition, title: "Boost jobs in the debug partition" }
  - { slug: warn-huge-environment, title: "Warn about very large submission environments" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download hold-large-jobs-for-review.lua](/assets/slurm-lua/hold-large-jobs-for-review.lua){: .download-link} 72 lines, Lua 5.1 to 5.4.

```lua
--[[
  hold-large-jobs-for-review.lua
  Hold very large jobs for administrator review

  Accept jobs above a size threshold but submit them held, and tell the
  user. An administrator looks at the request and releases it with scontrol
  release.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/hold-large-jobs-for-review/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local REVIEW_NODES = 64
local REVIEW_CPUS = 4096

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Line in the slurmctld log.
local function info(fmt, ...)
  slurm.log_info("%s", string.format(fmt, ...))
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

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

-- Submit the job held (priority 0) so an administrator has to release it.
local function hold(job_desc)
  job_desc.priority = 0
end

local function check(job_desc, part_list, uid, job_rec)
  if node_count(job_desc) >= REVIEW_NODES or cpu_count(job_desc) >= REVIEW_CPUS then
    hold(job_desc)
    note("Jobs this large are reviewed before they run. Your job is held; the HPC team will release it or contact you.")
    info("job_submit: held large job from uid %d for review", uid)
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
| `REVIEW_NODES` | `64` |  |
| `REVIEW_CPUS` | `4096` |  |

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
| min_nodes = 100 | accepted; priority = 0 |
| num_tasks = 8000 | accepted; priority = 0 |
| min_nodes = 2 | accepted; priority left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Setting priority 0 from the plugin makes an administrator hold; the user cannot release it themselves.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
