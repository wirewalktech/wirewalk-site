---
layout: script
title: "Keep the original request in the admin comment"
seo_title: "Keep the original request in the admin comment"
description: "Save the time limit, partition and QOS the user actually asked for in the admin comment before other rules rewrite them. Place it first in a chain of scripts."
summary: "Save the time limit, partition and QOS the user actually asked for in the admin comment before other rules rewrite them. Place it first in a chain of scripts."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "record-original-request.lua"
download: /assets/slurm-lua/record-original-request.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua keep the original request in the admin comment", "slurm logging and audit", "record original request"]
related:
  - { slug: log-submissions-to-jsonl, title: "Append submissions to a JSON lines file" }
  - { slug: log-large-requests, title: "Log unusually large job requests" }
  - { slug: submission-counters, title: "Count submissions per user and log totals" }
  - { slug: debug-dump-job-desc, title: "Dump the job request to the log for debugging" }
  - { slug: jobcomp-tag-admin-comment, title: "Add wait and run time to the admin comment" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download record-original-request.lua](/assets/slurm-lua/record-original-request.lua){: .download-link} 36 lines, Lua 5.1 to 5.4.

```lua
--[[
  record-original-request.lua
  Keep the original request in the admin comment

  Save the time limit, partition and QOS the user actually asked for in the
  admin comment before other rules rewrite them. Place it first in a chain
  of scripts.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/record-original-request/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local t = job_desc.time_limit
  local requested = string.format("req:time=%s,part=%s,qos=%s",
                                  (t == slurm.NO_VAL) and "-" or (t == slurm.INFINITE and "inf" or string.format("%d", t)),
                                  job_desc.partition or "-", job_desc.qos or "-")
  job_desc.admin_comment = requested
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
| time_limit = 90; partition = "gpu" | accepted; admin_comment = "req:time=90,part=gpu,qos=-" |
| a request with nothing set | accepted; admin_comment = "req:time=-,part=-,qos=-" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
