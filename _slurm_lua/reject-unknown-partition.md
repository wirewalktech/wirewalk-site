---
layout: script
title: "Reject unknown or inaccessible partition names"
seo_title: "Reject unknown or inaccessible partition names"
description: "Reject a partition name the user cannot use and list the ones they can. part_list only holds partitions the submitting user may access, so the list in the..."
summary: "Reject a partition name the user cannot use and list the ones they can. part_list only holds partitions the submitting user may access, so the list in the message is specific to them."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-unknown-partition.lua"
download: /assets/slurm-lua/reject-unknown-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject unknown or inaccessible partition names", "slurm partition routing", "reject unknown partition"]
related:
  - { slug: add-overflow-partition, title: "Add an overflow partition to every request" }
  - { slug: reject-multi-partition, title: "Reject jobs that list several partitions" }
  - { slug: cap-partition-list-length, title: "Limit how many partitions a job may list" }
  - { slug: alias-retired-partitions, title: "Rewrite retired partition names to new ones" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-unknown-partition.lua](/assets/slurm-lua/reject-unknown-partition.lua){: .download-link} 57 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-unknown-partition.lua
  Reject unknown or inaccessible partition names

  Reject a partition name the user cannot use and list the ones they can.
  part_list only holds partitions the submitting user may access, so the
  list in the message is specific to them.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-unknown-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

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
  for _, name in ipairs(partitions_of(job_desc)) do
    if part_list[name] == nil then
      local names = {}
      for n in pairs(part_list) do names[#names + 1] = n end
      table.sort(names)
      return reject_with(slurm.ESLURM_INVALID_PARTITION_NAME,
                         "Partition '%s' does not exist or is not open to you. You can use: %s.",
                         name, table.concat(names, ", "))
    end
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
| partition = "gpuu" | rejected (slurm.ESLURM_INVALID_PARTITION_NAME); message contains "batch, bigmem, debug, gpu, long" |
| partition = "gpu" | accepted |
| partition = "batch,nope" | rejected (slurm.ESLURM_INVALID_PARTITION_NAME) |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
