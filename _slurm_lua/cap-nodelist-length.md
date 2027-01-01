---
layout: script
title: "Cap the size of --nodelist requests"
seo_title: "Cap the size of --nodelist requests - Slurm job_submit.lua"
description: "Allow --nodelist but limit how many nodes it may name, so benchmark runs on a specific node remain possible while hand-built 200-node lists do not."
summary: "Allow --nodelist but limit how many nodes it may name, so benchmark runs on a specific node remain possible while hand-built 200-node lists do not."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-nodelist-length.lua"
download: /assets/slurm-lua/cap-nodelist-length.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap the size of --nodelist requests", "slurm constraints, features and node selection", "cap nodelist length"]
related:
  - { slug: lowercase-constraints, title: "Lowercase feature names in --constraint" }
  - { slug: default-feature-by-partition, title: "Add a default node feature per partition" }
  - { slug: validate-feature-names, title: "Reject unknown node feature names" }
  - { slug: default-cpu-architecture, title: "Pin jobs to the default CPU architecture" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-nodelist-length.lua](/assets/slurm-lua/cap-nodelist-length.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-nodelist-length.lua
  Cap the size of --nodelist requests

  Allow --nodelist but limit how many nodes it may name, so benchmark runs
  on a specific node remain possible while hand-built 200-node lists do not.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-nodelist-length/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_NAMED = 2

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local list = job_desc.req_nodes
  if list == nil then return slurm.SUCCESS end
  local count = 0
  for item in list:gmatch("[^,]+") do
    local lo, hi = item:match("%[(%d+)%-(%d+)%]")
    if lo then count = count + tonumber(hi) - tonumber(lo) + 1 else count = count + 1 end
  end
  if count > MAX_NAMED then
    return reject("--nodelist may name at most %d nodes.", MAX_NAMED)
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
| `MAX_NAMED` | `2` |  |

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
| req_nodes = "node[001-050]" | rejected (slurm.ERROR) |
| req_nodes = "node001,node002" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
