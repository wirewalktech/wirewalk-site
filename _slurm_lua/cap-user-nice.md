---
layout: script
title: "Cap how much nice a user can add"
seo_title: "Cap how much nice a user can add - Slurm job_submit.lua"
description: "Limit user-supplied positive nice values. Extremely large values are sometimes used to park jobs forever, which leaves dead entries in the queue."
summary: "Limit user-supplied positive nice values. Extremely large values are sometimes used to park jobs forever, which leaves dead entries in the queue."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-user-nice.lua"
download: /assets/slurm-lua/cap-user-nice.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap how much nice a user can add", "slurm priority, nice and holds", "cap user nice"]
related:
  - { slug: deprioritize-gpu-hoarding, title: "Add nice to jobs asking for many GPUs" }
  - { slug: nice-large-arrays, title: "Add a nice value to large job arrays" }
  - { slug: nice-by-job-size, title: "Scale nice value with job size" }
  - { slug: nice-by-account, title: "Apply a nice value by charge account" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-user-nice.lua](/assets/slurm-lua/cap-user-nice.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-user-nice.lua
  Cap how much nice a user can add

  Limit user-supplied positive nice values. Extremely large values are
  sometimes used to park jobs forever, which leaves dead entries in the
  queue.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-user-nice/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_NICE = 10000

local function check(job_desc, part_list, uid, job_rec)
  local n = job_desc.nice
  if n ~= slurm.NO_VAL and n - slurm.NICE_OFFSET > MAX_NICE then
    job_desc.nice = slurm.NICE_OFFSET + MAX_NICE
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
| `MAX_NICE` | `10000` |  |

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
| nice = 2149483648 | accepted; nice = 2147493648 |
| nice = 2147483698 | accepted; nice = 2147483698 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
