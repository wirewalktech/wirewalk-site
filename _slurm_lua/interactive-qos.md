---
layout: script
title: "Put interactive jobs under an interactive QOS"
seo_title: "Put interactive jobs under an interactive QOS (job_submit.lua)"
description: "Assign a dedicated QOS to interactive sessions that did not pick one. Per-user limits such as one running session then live in that QOS."
summary: "Assign a dedicated QOS to interactive sessions that did not pick one. Per-user limits such as one running session then live in that QOS."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: interactive
category_title: "Interactive jobs"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "interactive-qos.lua"
download: /assets/slurm-lua/interactive-qos.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua put interactive jobs under an interactive qos", "slurm interactive jobs", "interactive qos"]
related:
  - { slug: cap-interactive-nodes, title: "Limit interactive jobs to one node" }
  - { slug: interactive-priority-boost, title: "Boost the priority of interactive jobs" }
  - { slug: block-interactive-exclusive, title: "Reject --exclusive on interactive jobs" }
  - { slug: require-interactive-time, title: "Require a time limit on interactive jobs" }
  - { slug: block-output-under-system-dirs, title: "Block job I/O paths under system directories" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download interactive-qos.lua](/assets/slurm-lua/interactive-qos.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
--[[
  interactive-qos.lua
  Put interactive jobs under an interactive QOS

  Assign a dedicated QOS to interactive sessions that did not pick one.
  Per-user limits such as one running session then live in that QOS.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/interactive-qos/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local INTERACTIVE_QOS = "interactive" -- e.g. created with MaxJobsPerUser=2

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) and job_desc.qos == nil then
    job_desc.qos = INTERACTIVE_QOS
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
| `INTERACTIVE_QOS` | `"interactive"` | e.g. created with MaxJobsPerUser=2 |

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
| a request with nothing set | accepted; qos = "interactive" |
| script = "#!/bin/bash\n" | accepted; qos left unset |
| qos = "high" | accepted; qos = "high" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
