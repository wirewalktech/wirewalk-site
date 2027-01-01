---
layout: script
title: "Limit the number of heterogeneous job components"
seo_title: "Limit the number of heterogeneous job components"
description: "Allow heterogeneous jobs but cap how many components one may have. Each component is a job record of its own, and very wide het jobs are slow to schedule."
summary: "Allow heterogeneous jobs but cap how many components one may have. Each component is a job record of its own, and very wide het jobs are slow to schedule."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-het-job-components.lua"
download: /assets/slurm-lua/cap-het-job-components.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua limit the number of heterogeneous job components", "slurm containers, burst buffers and special flags", "cap het job components"]
related:
  - { slug: block-mcs-label, title: "Block user-supplied MCS labels" }
  - { slug: block-reboot-flag, title: "Block --reboot for ordinary users" }
  - { slug: restrict-container-paths, title: "Allow OCI container bundles only from approved paths" }
  - { slug: block-burst-buffer-requests, title: "Restrict burst buffer requests to approved accounts" }
  - { slug: cap-node-count, title: "Cap the number of nodes per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-het-job-components.lua](/assets/slurm-lua/cap-het-job-components.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-het-job-components.lua
  Limit the number of heterogeneous job components

  Allow heterogeneous jobs but cap how many components one may have. Each
  component is a job record of its own, and very wide het jobs are slow to
  schedule.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-het-job-components/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_COMPONENTS = 4

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local offset = job_desc.het_job_offset
  if offset ~= nil and offset ~= slurm.NO_VAL and offset >= MAX_COMPONENTS then
    return reject("Heterogeneous jobs may have at most %d components.", MAX_COMPONENTS)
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
| `MAX_COMPONENTS` | `4` |  |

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
| het_job_offset = 4 | rejected (slurm.ERROR) |
| het_job_offset = 3 | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
