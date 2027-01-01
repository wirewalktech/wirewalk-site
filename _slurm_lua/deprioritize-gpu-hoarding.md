---
layout: script
title: "Add nice to jobs asking for many GPUs"
seo_title: "Add nice to jobs asking for many GPUs - Slurm job_submit.lua"
description: "Add a nice value that grows with the number of GPUs requested, so one-GPU jobs are not stuck behind a wall of eight-GPU submissions from a single group."
summary: "Add a nice value that grows with the number of GPUs requested, so one-GPU jobs are not stuck behind a wall of eight-GPU submissions from a single group."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "deprioritize-gpu-hoarding.lua"
download: /assets/slurm-lua/deprioritize-gpu-hoarding.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add nice to jobs asking for many gpus", "slurm priority, nice and holds", "deprioritize gpu hoarding"]
related:
  - { slug: nice-large-arrays, title: "Add a nice value to large job arrays" }
  - { slug: nice-by-job-size, title: "Scale nice value with job size" }
  - { slug: nice-by-account, title: "Apply a nice value by charge account" }
  - { slug: site-factor-by-account, title: "Set the site priority factor by account" }
  - { slug: cap-gpus-per-node, title: "Cap GPUs requested per node" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download deprioritize-gpu-hoarding.lua](/assets/slurm-lua/deprioritize-gpu-hoarding.lua){: .download-link} 59 lines, Lua 5.1 to 5.4.

```lua
--[[
  deprioritize-gpu-hoarding.lua
  Add nice to jobs asking for many GPUs

  Add a nice value that grows with the number of GPUs requested, so one-GPU
  jobs are not stuck behind a wall of eight-GPU submissions from a single
  group.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/deprioritize-gpu-hoarding/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FREE_GPUS = 1 -- no penalty up to this many
local NICE_PER_GPU = 100

-- Count GPUs in one TRES string such as "gres/gpu:2" or "gres/gpu:a100:4,gres/tmp:1".
local function gpus_in(tres)
  local total = 0
  if tres == nil then return 0 end
  for item in string.gmatch(tres, "[^,]+") do
    if item:match("^gres/gpu") or item:match("^gpu") then
      total = total + (tonumber(item:match("[:=](%d+)$")) or 1)
    end
  end
  return total
end

-- GPUs requested per node, per job, per task or per socket, whichever the
-- user used. Returns 0 for a CPU-only job. The figure is per unit, not a
-- job total.
local function gpu_count(job_desc)
  return math.max(gpus_in(job_desc.tres_per_node), gpus_in(job_desc.tres_per_job),
                  gpus_in(job_desc.tres_per_task), gpus_in(job_desc.tres_per_socket))
end

local function check(job_desc, part_list, uid, job_rec)
  local gpus = gpu_count(job_desc)
  if gpus > FREE_GPUS and job_desc.nice == slurm.NO_VAL then
    job_desc.nice = slurm.NICE_OFFSET + (gpus - FREE_GPUS) * NICE_PER_GPU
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
| `FREE_GPUS` | `1` | no penalty up to this many |
| `NICE_PER_GPU` | `100` |  |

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
| tres_per_job = "gres/gpu:8" | accepted; nice = 2147484348 |
| tres_per_job = "gres/gpu:1" | accepted; nice left unset |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
