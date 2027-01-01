---
layout: script
title: "Pin jobs to the default CPU architecture"
seo_title: "Pin jobs to the default CPU architecture (job_submit.lua)"
description: "On clusters with both x86_64 and aarch64 nodes, add the default architecture feature to jobs that name neither, so binaries do not land on the wrong..."
summary: "On clusters with both x86_64 and aarch64 nodes, add the default architecture feature to jobs that name neither, so binaries do not land on the wrong instruction set."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-cpu-architecture.lua"
download: /assets/slurm-lua/default-cpu-architecture.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua pin jobs to the default cpu architecture", "slurm constraints, features and node selection", "default cpu architecture"]
related:
  - { slug: reject-complex-constraints, title: "Reject complex --constraint expressions" }
  - { slug: add-ib-feature-for-multinode, title: "Require InfiniBand nodes for multi-node jobs" }
  - { slug: block-nodelist-requests, title: "Block --nodelist for ordinary users" }
  - { slug: cap-excluded-nodes, title: "Limit how many nodes a job may exclude" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-cpu-architecture.lua](/assets/slurm-lua/default-cpu-architecture.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-cpu-architecture.lua
  Pin jobs to the default CPU architecture

  On clusters with both x86_64 and aarch64 nodes, add the default
  architecture feature to jobs that name neither, so binaries do not land on
  the wrong instruction set.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-cpu-architecture/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ARCHS = { "x86_64", "aarch64" } -- architecture feature names
local DEFAULT_ARCH = "x86_64"

-- AND a node feature onto whatever constraint the user already gave.
local function add_feature(job_desc, feature)
  if job_desc.features == nil or job_desc.features == "" then
    job_desc.features = feature
  elseif not string.find("&" .. job_desc.features .. "&", "&" .. feature .. "&", 1, true) then
    job_desc.features = "(" .. job_desc.features .. ")&" .. feature
  end
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features or ""
  for _, arch in ipairs(ARCHS) do
    if want:find(arch, 1, true) then return slurm.SUCCESS end
  end
  add_feature(job_desc, DEFAULT_ARCH)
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
| `ARCHS` | `{ "x86_64", "aarch64" }` | architecture feature names |
| `DEFAULT_ARCH` | `"x86_64"` |  |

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
| a request with nothing set | accepted; features = "x86_64" |
| features = "ib" | accepted; features = "(ib)&x86_64" |
| features = "aarch64" | accepted; features = "aarch64" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
