---
layout: script
title: "Set a default time limit from the QOS"
seo_title: "Set a default time limit from the QOS - Slurm job_submit.lua"
description: "Fill in a missing time limit from a table keyed by QOS name. Useful when one partition serves several QOS levels with very different typical runtimes."
summary: "Fill in a missing time limit from a table keyed by QOS name. Useful when one partition serves several QOS levels with very different typical runtimes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-time-limit-by-qos.lua"
download: /assets/slurm-lua/default-time-limit-by-qos.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set a default time limit from the qos", "slurm walltime and time limits", "default time limit by qos"]
related:
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
  - { slug: cap-gpu-hours, title: "Cap GPU-hours per Slurm job" }
  - { slug: require-time-limit, title: "Require a time limit on every Slurm job" }
  - { slug: cap-time-limit, title: "Cap Slurm job time limits cluster-wide" }
  - { slug: cap-gpu-job-time, title: "Cap time limits for GPU jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-time-limit-by-qos.lua](/assets/slurm-lua/default-time-limit-by-qos.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-time-limit-by-qos.lua
  Set a default time limit from the QOS

  Fill in a missing time limit from a table keyed by QOS name. Useful when
  one partition serves several QOS levels with very different typical
  runtimes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-time-limit-by-qos/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULTS = { short = 30, normal = 240, long = 2880 } -- minutes, by QOS name

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.time_limit ~= slurm.NO_VAL then return slurm.SUCCESS end
  local qos = job_desc.qos or job_desc.default_qos
  local mins = qos and DEFAULTS[qos]
  if mins then job_desc.time_limit = mins end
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
| `DEFAULTS` | `{ short = 30, normal = 240, long = 2880 }` | minutes, by QOS name |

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
| qos = "short" | accepted; time_limit = 30 |
| qos = "other" | accepted; time_limit left unset |
| qos = "long"; time_limit = 10 | accepted; time_limit = 10 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
