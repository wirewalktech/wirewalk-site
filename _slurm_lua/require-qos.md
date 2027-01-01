---
layout: script
title: "Require an explicit QOS on every job"
seo_title: "Require an explicit QOS on every job - Slurm job_submit.lua"
description: "Reject jobs submitted without --qos on clusters where the QOS decides priority and charging and there is no safe default."
summary: "Reject jobs submitted without --qos on clusters where the QOS decides priority and charging and there is no safe default."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-qos.lua"
download: /assets/slurm-lua/require-qos.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require an explicit qos on every job", "slurm accounts, qos and wckeys", "require qos"]
related:
  - { slug: default-qos-by-partition, title: "Set the default QOS from the partition" }
  - { slug: qos-by-time-limit, title: "Assign a QOS from the job time limit" }
  - { slug: explain-qos-not-allowed, title: "Explain which QOS a user may request" }
  - { slug: block-suspended-associations, title: "Reject jobs from associations marked suspended" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-qos.lua](/assets/slurm-lua/require-qos.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-qos.lua
  Require an explicit QOS on every job

  Reject jobs submitted without --qos on clusters where the QOS decides
  priority and charging and there is no safe default.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-qos/
  Wirewalk Advisory. Provided as is, without warranty.
]]


-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos == nil then
    return reject_with(slurm.ESLURM_INVALID_QOS, "Specify a QOS with --qos. Yours: %s.", job_desc.assoc_qos or "none found")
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

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| a request with nothing set | rejected (slurm.ESLURM_INVALID_QOS) |
| qos = "normal" | accepted |
| assoc_qos = "normal,long" | rejected (slurm.ESLURM_INVALID_QOS); message contains "normal,long" |

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
