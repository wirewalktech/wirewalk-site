---
layout: script
title: "Add an overflow partition to every request"
seo_title: "Add an overflow partition to every request (job_submit.lua)"
description: "Append a second partition to single-partition requests so the job starts in whichever has room first."
summary: "Append a second partition to single-partition requests so the job starts in whichever has room first. A common way to let jobs spill onto idle condo or preemptible nodes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "add-overflow-partition.lua"
download: /assets/slurm-lua/add-overflow-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add an overflow partition to every request", "slurm partition routing", "add overflow partition"]
related:
  - { slug: reject-multi-partition, title: "Reject jobs that list several partitions" }
  - { slug: cap-partition-list-length, title: "Limit how many partitions a job may list" }
  - { slug: alias-retired-partitions, title: "Rewrite retired partition names to new ones" }
  - { slug: default-partition-by-account, title: "Choose the default partition from the account" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download add-overflow-partition.lua](/assets/slurm-lua/add-overflow-partition.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  add-overflow-partition.lua
  Add an overflow partition to every request

  Append a second partition to single-partition requests so the job starts
  in whichever has room first. A common way to let jobs spill onto idle
  condo or preemptible nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/add-overflow-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local OVERFLOW = { batch = "long" } -- primary partition -> overflow partition

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  local names = partitions_of(job_desc)
  if #names == 1 and OVERFLOW[names[1]] then
    job_desc.partition = names[1] .. "," .. OVERFLOW[names[1]]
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
| `OVERFLOW` | `{ batch = "long" }` | primary partition -> overflow partition |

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
| partition = "batch" | accepted; partition = "batch,long" |
| partition = "gpu" | accepted; partition = "gpu" |
| partition = "batch,debug" | accepted; partition = "batch,debug" |
| a request with nothing set | accepted; partition left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The job must be valid in both partitions (time limit, node count, account access) or it is rejected.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
