---
layout: script
title: "Prefer newer nodes with a soft constraint"
seo_title: "Prefer newer nodes with a soft constraint (job_submit.lua)"
description: "Set --prefer to the newest node generation for jobs that did not set it. The scheduler uses those nodes when they are free and falls back to older ones..."
summary: "Set --prefer to the newest node generation for jobs that did not set it. The scheduler uses those nodes when they are free and falls back to older ones when they are not."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "prefer-newer-nodes.lua"
download: /assets/slurm-lua/prefer-newer-nodes.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua prefer newer nodes with a soft constraint", "slurm constraints, features and node selection", "prefer newer nodes"]
related:
  - { slug: feature-partition-conflicts, title: "Reject features that do not exist in the partition" }
  - { slug: translate-feature-aliases, title: "Translate old feature names to current ones" }
  - { slug: exclusive-for-wide-jobs, title: "Make wide jobs exclusive automatically" }
  - { slug: block-exclusive-small-jobs, title: "Reject --exclusive on small jobs" }
  - { slug: cap-total-job-memory, title: "Cap total memory across all nodes of a job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download prefer-newer-nodes.lua](/assets/slurm-lua/prefer-newer-nodes.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  prefer-newer-nodes.lua
  Prefer newer nodes with a soft constraint

  Set --prefer to the newest node generation for jobs that did not set it.
  The scheduler uses those nodes when they are free and falls back to older
  ones when they are not.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prefer-newer-nodes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PREFERRED = "icelake" -- feature on the nodes to try first

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.prefer == nil and job_desc.features == nil then
    job_desc.prefer = PREFERRED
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
| `PREFERRED` | `"icelake"` | feature on the nodes to try first |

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
| a request with nothing set | accepted; prefer = "icelake" |
| features = "skylake" | accepted; prefer left unset |
| prefer = "x" | accepted; prefer = "x" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- --prefer needs a Slurm release that supports soft constraints (22.05 or later).
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
