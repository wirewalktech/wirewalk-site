---
layout: script
title: "Route jobs to a partition by time limit"
seo_title: "Route jobs to a partition by time limit - Slurm job_submit.lua"
description: "Choose a partition from the time limit when the user named none: short jobs to the debug partition, long ones to the long partition, the rest to the default."
summary: "Choose a partition from the time limit when the user named none: short jobs to the debug partition, long ones to the long partition, the rest to the default."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "route-by-time-limit.lua"
download: /assets/slurm-lua/route-by-time-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua route jobs to a partition by time limit", "slurm partition routing", "route by time limit"]
related:
  - { slug: route-bigmem-by-memory, title: "Route large-memory jobs to the bigmem partition" }
  - { slug: route-by-node-count, title: "Route jobs to a partition by node count" }
  - { slug: reject-unknown-partition, title: "Reject unknown or inaccessible partition names" }
  - { slug: add-overflow-partition, title: "Add an overflow partition to every request" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download route-by-time-limit.lua](/assets/slurm-lua/route-by-time-limit.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  route-by-time-limit.lua
  Route jobs to a partition by time limit

  Choose a partition from the time limit when the user named none: short
  jobs to the debug partition, long ones to the long partition, the rest to
  the default.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/route-by-time-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local RULES = {                               -- first match wins; upto is in minutes
  { upto = 30,   partition = "debug" },
  { upto = 2880, partition = "batch" },
}
local LONGEST = "long" -- anything longer, including UNLIMITED

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil then return slurm.SUCCESS end
  local t = job_desc.time_limit
  if t == slurm.NO_VAL then return slurm.SUCCESS end
  for _, rule in ipairs(RULES) do
    if t ~= slurm.INFINITE and t <= rule.upto then
      job_desc.partition = rule.partition
      return slurm.SUCCESS
    end
  end
  job_desc.partition = LONGEST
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
| `RULES` | `table, see script` | first match wins; upto is in minutes |
| `LONGEST` | `"long"` | anything longer, including UNLIMITED |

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
| time_limit = 20 | accepted; partition = "debug" |
| time_limit = 600 | accepted; partition = "batch" |
| time_limit = 9000 | accepted; partition = "long" |
| time_limit = INFINITE | accepted; partition = "long" |
| a request with nothing set | accepted; partition left unset |
| time_limit = 20; partition = "gpu" | accepted; partition = "gpu" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 6 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
