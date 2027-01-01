---
layout: script
title: "Remove socket and core layout constraints"
seo_title: "Remove socket and core layout constraints (job_submit.lua)"
description: "Clear --sockets-per-node and --cores-per-socket from requests. Copied from old scripts, they silently restrict a job to one node type and make it wait for..."
summary: "Clear --sockets-per-node and --cores-per-socket from requests. Copied from old scripts, they silently restrict a job to one node type and make it wait for no reason."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "strip-socket-core-constraints.lua"
download: /assets/slurm-lua/strip-socket-core-constraints.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua remove socket and core layout constraints", "slurm cpu, task and node counts", "strip socket core constraints"]
related:
  - { slug: reject-contiguous, title: "Reject --contiguous node requests" }
  - { slug: block-core-spec, title: "Block --core-spec and --thread-spec" }
  - { slug: require-whole-node-cpu-multiples, title: "Require whole-node CPU counts on exclusive partitions" }
  - { slug: cap-task-count, title: "Cap the number of tasks per job" }
  - { slug: cap-core-hours, title: "Cap core-hours per Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download strip-socket-core-constraints.lua](/assets/slurm-lua/strip-socket-core-constraints.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  strip-socket-core-constraints.lua
  Remove socket and core layout constraints

  Clear --sockets-per-node and --cores-per-socket from requests. Copied from
  old scripts, they silently restrict a job to one node type and make it
  wait for no reason.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strip-socket-core-constraints/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local changed = false
  if job_desc.sockets_per_node ~= slurm.NO_VAL16 then job_desc.sockets_per_node = slurm.NO_VAL16; changed = true end
  if job_desc.cores_per_socket ~= slurm.NO_VAL16 then job_desc.cores_per_socket = slurm.NO_VAL16; changed = true end
  if changed then note("Socket and core layout options were removed; use --cpus-per-task and --constraint instead.") end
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
| sockets_per_node = 2; cores_per_socket = 16 | accepted; sockets_per_node = NO_VAL16; cores_per_socket = NO_VAL16 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
