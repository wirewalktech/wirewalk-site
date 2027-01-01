---
layout: script
title: "Choose the default partition from the submit host"
seo_title: "Choose the default partition from the submit host"
description: "Pick the default partition from the login node the job was submitted on, for sites with separate login nodes per cluster section or architecture."
summary: "Pick the default partition from the login node the job was submitted on, for sites with separate login nodes per cluster section or architecture."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-partition-by-submit-host.lua"
download: /assets/slurm-lua/default-partition-by-submit-host.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua choose the default partition from the submit host", "slurm partition routing", "default partition by submit host"]
related:
  - { slug: warn-partition-down, title: "Warn when a job targets a partition that is down" }
  - { slug: route-serial-jobs, title: "Route single-core jobs to a serial partition" }
  - { slug: route-array-jobs, title: "Route job arrays to a high-throughput partition" }
  - { slug: debug-partition-guard, title: "Keep the debug partition for small test jobs" }
  - { slug: tag-admin-comment-submit-host, title: "Record the submit host in the admin comment" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-partition-by-submit-host.lua](/assets/slurm-lua/default-partition-by-submit-host.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-partition-by-submit-host.lua
  Choose the default partition from the submit host

  Pick the default partition from the login node the job was submitted on,
  for sites with separate login nodes per cluster section or architecture.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-partition-by-submit-host/
  Wirewalk Advisory. Provided as is, without warranty.
]]


-- Settings. Edit these for your site.
local BY_HOST_PREFIX = { ["gpu-login"] = "gpu", ["arm-login"] = "long" } -- hostname prefix -> partition

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.partition ~= nil or job_desc.alloc_node == nil then return slurm.SUCCESS end
  for prefix, target in pairs(BY_HOST_PREFIX) do
    if job_desc.alloc_node:sub(1, #prefix) == prefix then
      job_desc.partition = target
      return slurm.SUCCESS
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

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BY_HOST_PREFIX` | `{ ["gpu-login"] = "gpu", ["arm-login"] = "long" }` | hostname prefix -> partition |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| alloc_node = "gpu-login02" | accepted; partition = "gpu" |
| alloc_node = "login01" | accepted; partition left unset |
| alloc_node = "gpu-login02"; partition = "batch" | accepted; partition = "batch" |

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
