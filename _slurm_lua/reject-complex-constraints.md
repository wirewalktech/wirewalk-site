---
layout: script
title: "Reject complex --constraint expressions"
seo_title: "Reject complex --constraint expressions - Slurm job_submit.lua"
description: "Allow simple AND lists in --constraint and reject OR, counts and bracket syntax, which are expensive to schedule and easy to get subtly wrong."
summary: "Allow simple AND lists in --constraint and reject OR, counts and bracket syntax, which are expensive to schedule and easy to get subtly wrong."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "reject-complex-constraints.lua"
download: /assets/slurm-lua/reject-complex-constraints.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject complex --constraint expressions", "slurm constraints, features and node selection", "reject complex constraints"]
related:
  - { slug: add-ib-feature-for-multinode, title: "Require InfiniBand nodes for multi-node jobs" }
  - { slug: block-nodelist-requests, title: "Block --nodelist for ordinary users" }
  - { slug: cap-excluded-nodes, title: "Limit how many nodes a job may exclude" }
  - { slug: cap-switch-wait, title: "Cap --switches count and wait time" }
  - { slug: cli-validate-constraint-names, title: "Check --constraint feature names in the client" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download reject-complex-constraints.lua](/assets/slurm-lua/reject-complex-constraints.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  reject-complex-constraints.lua
  Reject complex --constraint expressions

  Allow simple AND lists in --constraint and reject OR, counts and bracket
  syntax, which are expensive to schedule and easy to get subtly wrong.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-complex-constraints/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want ~= nil and want:find("[|%[%]%*%(%)]") then
    return reject("Only simple constraints are accepted (feature or feature&feature), not '%s'.", want)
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
| features = "[a*2&b*4]" | rejected (slurm.ERROR) |
| features = "a\|b" | rejected (slurm.ERROR) |
| features = "a&b" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Run before any script that adds features with parentheses, or their output will be rejected on scontrol update.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
