---
layout: script
title: "Reject unknown node feature names"
seo_title: "Reject unknown node feature names - Slurm job_submit.lua"
description: "Check every name in --constraint against the list of features defined on the cluster and reject typos, which would otherwise leave the job pending forever."
summary: "Check every name in --constraint against the list of features defined on the cluster and reject typos, which would otherwise leave the job pending forever."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "validate-feature-names.lua"
download: /assets/slurm-lua/validate-feature-names.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject unknown node feature names", "slurm constraints, features and node selection", "validate feature names"]
related:
  - { slug: default-cpu-architecture, title: "Pin jobs to the default CPU architecture" }
  - { slug: reject-complex-constraints, title: "Reject complex --constraint expressions" }
  - { slug: add-ib-feature-for-multinode, title: "Require InfiniBand nodes for multi-node jobs" }
  - { slug: block-nodelist-requests, title: "Block --nodelist for ordinary users" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download validate-feature-names.lua](/assets/slurm-lua/validate-feature-names.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  validate-feature-names.lua
  Reject unknown node feature names

  Check every name in --constraint against the list of features defined on
  the cluster and reject typos, which would otherwise leave the job pending
  forever.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-feature-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KNOWN = { icelake = true, skylake = true, a100 = true, ib = true, avx512 = true }
local KNOWN_NAMES = "a100, avx512, ib, icelake, skylake"

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  for name in want:gmatch("[%w_%-%.]+") do
    if not tonumber(name) and not KNOWN[name] then
      return reject_with(slurm.ESLURM_INVALID_FEATURE, "Unknown node feature '%s'. Known features: %s.", name, KNOWN_NAMES)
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
| `KNOWN` | `{ icelake = true, skylake = true, a100 = true, ib = true, a…` |  |
| `KNOWN_NAMES` | `"a100, avx512, ib, icelake, skylake"` |  |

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
| features = "icelake&ib" | accepted |
| features = "icelak" | rejected (slurm.ESLURM_INVALID_FEATURE) |
| features = "[icelake*2&skylake*4]" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
