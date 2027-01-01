---
layout: script
title: "Cap --switches count and wait time"
seo_title: "Cap --switches count and wait time - Slurm job_submit.lua"
description: "Limit how long a job may hold out for a tight switch layout. Unbounded --switches=1 requests can keep a large job pending while suitable nodes sit idle."
summary: "Limit how long a job may hold out for a tight switch layout. Unbounded --switches=1 requests can keep a large job pending while suitable nodes sit idle."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-switch-wait.lua"
download: /assets/slurm-lua/cap-switch-wait.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap --switches count and wait time", "slurm constraints, features and node selection", "cap switch wait"]
related:
  - { slug: prefer-newer-nodes, title: "Prefer newer nodes with a soft constraint" }
  - { slug: feature-partition-conflicts, title: "Reject features that do not exist in the partition" }
  - { slug: translate-feature-aliases, title: "Translate old feature names to current ones" }
  - { slug: exclusive-for-wide-jobs, title: "Make wide jobs exclusive automatically" }
  - { slug: jobcomp-tag-admin-comment, title: "Add wait and run time to the admin comment" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-switch-wait.lua](/assets/slurm-lua/cap-switch-wait.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-switch-wait.lua
  Cap --switches count and wait time

  Limit how long a job may hold out for a tight switch layout. Unbounded
  --switches=1 requests can keep a large job pending while suitable nodes
  sit idle.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-switch-wait/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_WAIT_SECONDS = 3600

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.req_switch ~= slurm.NO_VAL and job_desc.req_switch > 0 then
    if job_desc.wait4switch == slurm.NO_VAL or job_desc.wait4switch > MAX_WAIT_SECONDS then
      job_desc.wait4switch = MAX_WAIT_SECONDS
      note("Maximum wait for --switches set to %d minutes.", math.floor(MAX_WAIT_SECONDS / 60))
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
| `MAX_WAIT_SECONDS` | `3600` |  |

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
| req_switch = 1 | accepted; wait4switch = 3600 |
| req_switch = 1; wait4switch = 86400 | accepted; wait4switch = 3600 |
| req_switch = 1; wait4switch = 60 | accepted; wait4switch = 60 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
