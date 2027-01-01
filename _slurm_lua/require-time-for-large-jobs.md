---
layout: script
title: "Require a time limit only on multi-node jobs"
seo_title: "Require a time limit only on multi-node jobs (job_submit.lua)"
description: "Let small jobs fall back to the partition default but insist on an explicit --time once a job asks for more than a set number of nodes."
summary: "Let small jobs fall back to the partition default but insist on an explicit --time once a job asks for more than a set number of nodes. Large jobs are the ones backfill has to plan around."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: time-limits
category_title: "Walltime and time limits"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-time-for-large-jobs.lua"
download: /assets/slurm-lua/require-time-for-large-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a time limit only on multi-node jobs", "slurm walltime and time limits", "require time for large jobs"]
related:
  - { slug: limit-begin-time-horizon, title: "Limit how far ahead --begin can defer a job" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
  - { slug: default-time-limit-by-qos, title: "Set a default time limit from the QOS" }
  - { slug: min-time-limit-floor, title: "Raise very short time limits to a floor" }
  - { slug: single-node-partition-guard, title: "Keep multi-node jobs out of serial partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-time-for-large-jobs.lua](/assets/slurm-lua/require-time-for-large-jobs.lua){: .download-link} 50 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-time-for-large-jobs.lua
  Require a time limit only on multi-node jobs

  Let small jobs fall back to the partition default but insist on an
  explicit --time once a job asks for more than a set number of nodes. Large
  jobs are the ones backfill has to plan around.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-time-for-large-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NODES = 4 -- jobs above this node count must give a time limit

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.time_limit == slurm.NO_VAL and node_count(job_desc) > NODES then
    return reject("Jobs using more than %d nodes must set --time.", NODES)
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
| `NODES` | `4` | jobs above this node count must give a time limit |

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
| min_nodes = 8 | rejected (slurm.ERROR) |
| min_nodes = 8; time_limit = 60 | accepted |
| min_nodes = 4 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
