---
layout: script
title: "Set a default time limit per partition"
seo_title: "Set a default time limit per partition - Slurm job_submit.lua"
description: "Fill in a short default time limit when the user gave none, using a table keyed by partition."
summary: "Fill in a short default time limit when the user gave none, using a table keyed by partition. Unlike DefaultTime in slurm.conf the default is visible in the plugin and the user is told about it."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-time-limit-by-partition.lua"
download: /assets/slurm-lua/default-time-limit-by-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set a default time limit per partition", "slurm walltime and time limits", "default time limit by partition"]
related:
  - { slug: reject-unlimited-time, title: "Reject jobs that ask for unlimited time" }
  - { slug: round-time-limit-up, title: "Round time limits up to a fixed step" }
  - { slug: time-limit-vs-partition-max, title: "Reject time limits above the partition MaxTime" }
  - { slug: cap-time-by-partition-table, title: "Apply per-partition time caps from a table" }
  - { slug: route-by-time-limit, title: "Route jobs to a partition by time limit" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-time-limit-by-partition.lua](/assets/slurm-lua/default-time-limit-by-partition.lua){: .download-link} 61 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-time-limit-by-partition.lua
  Set a default time limit per partition

  Fill in a short default time limit when the user gave none, using a table
  keyed by partition. Unlike DefaultTime in slurm.conf the default is
  visible in the plugin and the user is told about it.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-time-limit-by-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULTS = { batch = 60, debug = 10, gpu = 120 } -- minutes, by partition name
local FALLBACK = 30 -- minutes, for partitions not listed

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Name of the cluster default partition as seen by this user, or nil.
local function default_partition(part_list)
  for name, part in pairs(part_list) do
    if part.flag_default == 1 then return name end
  end
  return nil
end

-- Minutes as D-HH:MM for messages.
local function fmt_time(mins)
  local d = math.floor(mins / 1440)
  local h = math.floor((mins % 1440) / 60)
  local m = math.floor(mins % 60)
  return string.format("%d-%02d:%02d", d, h, m)
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.time_limit ~= slurm.NO_VAL then return slurm.SUCCESS end
  local part = job_desc.partition or default_partition(part_list)
  local mins = DEFAULTS[part] or FALLBACK
  job_desc.time_limit = mins
  note("No --time given; using %s for partition %s.", fmt_time(mins), part or "(default)")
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
| `DEFAULTS` | `{ batch = 60, debug = 10, gpu = 120 }` | minutes, by partition name |
| `FALLBACK` | `30` | minutes, for partitions not listed |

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
| a request with nothing set | accepted; time_limit = 60 |
| partition = "gpu" | accepted; time_limit = 120 |
| partition = "long" | accepted; time_limit = 30 |
| time_limit = 5 | accepted; time_limit = 5 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A request naming several partitions (-p a,b) is not in the table and gets the fallback.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
