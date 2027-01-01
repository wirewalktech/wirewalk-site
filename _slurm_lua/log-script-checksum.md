---
layout: script
title: "Log a checksum of each batch script"
seo_title: "Log a checksum of each batch script - Slurm job_submit.lua"
description: "Compute a simple checksum of the batch script and log it with the job owner. Identical checksums across users or over time show who is running the same..."
summary: "Compute a simple checksum of the batch script and log it with the job owner. Identical checksums across users or over time show who is running the same workflow."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "log-script-checksum.lua"
download: /assets/slurm-lua/log-script-checksum.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua log a checksum of each batch script", "slurm logging and audit", "log script checksum"]
related:
  - { slug: log-gpu-requests, title: "Log every GPU request" }
  - { slug: record-original-request, title: "Keep the original request in the admin comment" }
  - { slug: log-submissions-to-jsonl, title: "Append submissions to a JSON lines file" }
  - { slug: log-large-requests, title: "Log unusually large job requests" }
  - { slug: inject-script-preamble, title: "Insert a site preamble into every batch script" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download log-script-checksum.lua](/assets/slurm-lua/log-script-checksum.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  log-script-checksum.lua
  Log a checksum of each batch script

  Compute a simple checksum of the batch script and log it with the job
  owner. Identical checksums across users or over time show who is running
  the same workflow.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-script-checksum/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local a, b = 1, 0
  local script = job_desc.script
  for i = 1, #script do
    a = (a + script:byte(i)) % 65521
    b = (b + a) % 65521
  end
  slurm.log_info("job_submit: user=%s script_bytes=%d adler32=%04x%04x", tostring(job_desc.user_name), #script, b, a)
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
| script = "Wikipedia"; user_name = "alice" | accepted; message contains "adler32=11e60398" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Adler-32 is a fingerprint for grouping, not a cryptographic hash.
- The loop is per byte; combine with a script size cap so a huge script cannot stall the controller.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
