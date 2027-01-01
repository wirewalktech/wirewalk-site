---
layout: script
title: "Ignore user-supplied --priority values"
seo_title: "Ignore user-supplied --priority values - Slurm job_submit.lua"
description: "Clear --priority values sent by ordinary users while leaving --hold (priority 0) alone. Stops confusion where users believe --priority=TOP moved their job up."
summary: "Clear --priority values sent by ordinary users while leaving --hold (priority 0) alone. Stops confusion where users believe --priority=TOP moved their job up."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-user-priority-option.lua"
download: /assets/slurm-lua/block-user-priority-option.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua ignore user-supplied --priority values", "slurm priority, nice and holds", "block user priority option"]
related:
  - { slug: nice-by-time-limit, title: "Scale nice value with requested walltime" }
  - { slug: site-factor-from-qos-priority, title: "Copy QOS priority into the site factor" }
  - { slug: site-factor-debug-partition, title: "Boost jobs in the debug partition" }
  - { slug: hold-jobs-for-listed-users, title: "Submit jobs from listed users in held state" }
  - { slug: pick-highest-priority-qos, title: "Pick the user's highest-priority QOS automatically" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-user-priority-option.lua](/assets/slurm-lua/block-user-priority-option.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-user-priority-option.lua
  Ignore user-supplied --priority values

  Clear --priority values sent by ordinary users while leaving --hold
  (priority 0) alone. Stops confusion where users believe --priority=TOP
  moved their job up.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-user-priority-option/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local p = job_desc.priority
  if uid ~= 0 and p ~= slurm.NO_VAL and p ~= 0 then
    job_desc.priority = slurm.NO_VAL
    note("--priority can only be set by administrators and was ignored.")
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
| priority = 100000 | accepted; priority = NO_VAL |
| priority = 0 | accepted; priority = 0 |
| priority = 100000; submitted by root | accepted; priority = 100000 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
