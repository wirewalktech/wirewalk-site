---
layout: script
title: "Lowercase partition names in submissions"
seo_title: "Lowercase partition names in submissions (job_submit.lua)"
description: "Convert the partition name to lower case before Slurm looks it up. Partition names are case sensitive, and -p GPU from a user coming from another site..."
summary: "Convert the partition name to lower case before Slurm looks it up. Partition names are case sensitive, and -p GPU from a user coming from another site otherwise fails."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "normalize-partition-case.lua"
download: /assets/slurm-lua/normalize-partition-case.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua lowercase partition names in submissions", "slurm partition routing", "normalize partition case"]
related:
  - { slug: route-by-qos, title: "Choose the partition from the requested QOS" }
  - { slug: block-account-in-partition, title: "Block certain accounts from certain partitions" }
  - { slug: route-by-time-limit, title: "Route jobs to a partition by time limit" }
  - { slug: route-bigmem-by-memory, title: "Route large-memory jobs to the bigmem partition" }
  - { slug: normalize-account-case, title: "Lowercase account names in submissions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download normalize-partition-case.lua](/assets/slurm-lua/normalize-partition-case.lua){: .download-link} 34 lines, Lua 5.1 to 5.4.

```lua
--[[
  normalize-partition-case.lua
  Lowercase partition names in submissions

  Convert the partition name to lower case before Slurm looks it up.
  Partition names are case sensitive, and -p GPU from a user coming from
  another site otherwise fails.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/normalize-partition-case/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil and job_desc.partition ~= job_desc.partition:lower() then
    job_desc.partition = job_desc.partition:lower()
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
| partition = "GPU" | accepted; partition = "gpu" |
| partition = "Batch,Debug" | accepted; partition = "batch,debug" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
