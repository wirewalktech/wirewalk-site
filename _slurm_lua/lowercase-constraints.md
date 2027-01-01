---
layout: script
title: "Lowercase feature names in --constraint"
seo_title: "Lowercase feature names in --constraint - Slurm job_submit.lua"
description: "Convert --constraint to lower case. Feature matching is case sensitive, and users routinely type GPU model and CPU names in upper case."
summary: "Convert --constraint to lower case. Feature matching is case sensitive, and users routinely type GPU model and CPU names in upper case."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "lowercase-constraints.lua"
download: /assets/slurm-lua/lowercase-constraints.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua lowercase feature names in --constraint", "slurm constraints, features and node selection", "lowercase constraints"]
related:
  - { slug: default-feature-by-partition, title: "Add a default node feature per partition" }
  - { slug: validate-feature-names, title: "Reject unknown node feature names" }
  - { slug: default-cpu-architecture, title: "Pin jobs to the default CPU architecture" }
  - { slug: reject-complex-constraints, title: "Reject complex --constraint expressions" }
  - { slug: cli-validate-constraint-names, title: "Check --constraint feature names in the client" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download lowercase-constraints.lua](/assets/slurm-lua/lowercase-constraints.lua){: .download-link} 32 lines, Lua 5.1 to 5.4.

```lua
--[[
  lowercase-constraints.lua
  Lowercase feature names in --constraint

  Convert --constraint to lower case. Feature matching is case sensitive,
  and users routinely type GPU model and CPU names in upper case.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/lowercase-constraints/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want ~= nil and want ~= want:lower() then job_desc.features = want:lower() end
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
| features = "A100&IB" | accepted; features = "a100&ib" |
| features = "ib" | accepted; features = "ib" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Only safe when every feature on the cluster is defined in lower case.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
