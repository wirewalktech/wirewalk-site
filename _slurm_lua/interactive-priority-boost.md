---
layout: script
title: "Boost the priority of interactive jobs"
seo_title: "Boost the priority of interactive jobs - Slurm job_submit.lua"
description: "Give interactive sessions a site factor bonus so a person waiting at a prompt gets nodes ahead of batch jobs that can wait."
summary: "Give interactive sessions a site factor bonus so a person waiting at a prompt gets nodes ahead of batch jobs that can wait."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "interactive-priority-boost.lua"
download: /assets/slurm-lua/interactive-priority-boost.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua boost the priority of interactive jobs", "slurm interactive jobs", "interactive priority boost"]
related:
  - { slug: block-interactive-exclusive, title: "Reject --exclusive on interactive jobs" }
  - { slug: require-interactive-time, title: "Require a time limit on interactive jobs" }
  - { slug: cap-interactive-memory, title: "Cap memory for interactive jobs" }
  - { slug: interactive-no-requeue, title: "Turn off requeue for interactive jobs" }
  - { slug: site-factor-short-jobs, title: "Boost short jobs with the site priority factor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download interactive-priority-boost.lua](/assets/slurm-lua/interactive-priority-boost.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  interactive-priority-boost.lua
  Boost the priority of interactive jobs

  Give interactive sessions a site factor bonus so a person waiting at a
  prompt gets nodes ahead of batch jobs that can wait.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/interactive-priority-boost/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BONUS = 10000

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then job_desc.site_factor = BONUS end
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
| `BONUS` | `10000` |  |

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
| a request with nothing set | accepted; site_factor = 10000 |
| script = "#!/bin/bash\n" | accepted; site_factor left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Has no effect unless PriorityWeightSite is set. Pair it with a size cap or people will use salloc to jump the queue.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
