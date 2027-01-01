---
layout: script
title: "Validate #BB_LUA directives at submit time"
seo_title: "Validate #BB_LUA directives at submit time (burst_buffer.lua)"
description: "Check the burst buffer lines in a job script when it is submitted and reject unknown verbs or missing arguments with a readable message, before the job..."
summary: "Check the burst buffer lines in a job script when it is submitted and reject unknown verbs or missing arguments with a readable message, before the job ever queues."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: burst-buffer
category_title: "Burst buffer plugin scripts"
kind_label: "Slurm burst_buffer/lua script"
code_language: lua
filename: "bb-validate-directives.lua"
download: /assets/slurm-lua/bb-validate-directives.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm burst_buffer lua validate #bb_lua directives at submit time", "slurm burst buffer plugin scripts", "bb validate directives"]
related:
  - { slug: bb-stage-in-copy, title: "Stage input data in before a job starts" }
  - { slug: bb-stage-out-copy, title: "Stage results out after a job ends" }
  - { slug: bb-pools-from-df, title: "Report burst buffer pool size from df" }
  - { slug: bb-status-report, title: "Answer scontrol show bbstat with usage per job" }
  - { slug: validate-dependency-syntax, title: "Validate --dependency strings at submit time" }
---
{% raw %}
## Where it runs

This is a `burst_buffer/lua` script. slurmctld calls its `slurm_bb_*` functions at fixed points in a job's life: when the job is submitted, before it starts, and after it ends. The file defines every function the plugin requires; the ones this script does not need simply return success.

## The script

[Download bb-validate-directives.lua](/assets/slurm-lua/bb-validate-directives.lua){: .download-link} 93 lines, Lua 5.1 to 5.4.

```lua
--[[
  bb-validate-directives.lua
  Validate #BB_LUA directives at submit time

  Check the burst buffer lines in a job script when it is submitted and
  reject unknown verbs or missing arguments with a readable message, before
  the job ever queues.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-validate-directives/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local VERBS = { create = 0, stage_in = 2, stage_out = 2 } -- directive -> number of required arguments

function slurm_bb_job_process(job_script, uid, gid, job_info)
  local fh = io.open(job_script, "r")
  if fh == nil then return slurm.ERROR, "cannot read job script" end
  for line in fh:lines() do
    local verb, rest = line:match("^#BB_LUA%s+(%S+)%s*(.*)$")
    if verb ~= nil then
      local need = VERBS[verb]
      if need == nil then
        fh:close()
        return slurm.ERROR, string.format("Unknown burst buffer directive '%s'. Valid: create, stage_in, stage_out.", verb)
      end
      local count = 0
      for _ in rest:gmatch("%S+") do count = count + 1 end
      if count < need then
        fh:close()
        return slurm.ERROR, string.format("'#BB_LUA %s' needs %d argument(s).", verb, need)
      end
    end
  end
  fh:close()
  return slurm.SUCCESS
end

function slurm_bb_pools()
  return slurm.SUCCESS, '{"pools":[{"id":"scratch","quantity":1000,"granularity":1}]}'
end

function slurm_bb_job_teardown(job_id, job_script, hurry, uid, gid)
  return slurm.SUCCESS
end

function slurm_bb_setup(job_id, uid, gid, pool, bb_size, job_script, job_info)
  return slurm.SUCCESS
end

function slurm_bb_data_in(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_test_data_in(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_real_size(job_id, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_paths(job_id, job_script, path_file, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_pre_run(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_post_run(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_data_out(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_test_data_out(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_get_status(uid, gid, ...)
  return slurm.SUCCESS, "ok\n"
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `VERBS` | `{ create = 0, stage_in = 2, stage_out = 2 }` | directive -> number of required arguments |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `burst_buffer.lua`.
2. Set `BurstBufferType=burst_buffer/lua` in `slurm.conf` and create `burst_buffer.conf` (the default directive prefix is `#BB_LUA`).
3. Restart slurmctld, then check with `scontrol show burstbuffer`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| slurm_bb_job_process("/tmp/s", "1000", "1000", job_info); /tmp/s contains "#!/bin/bash\n#BB_LUA stage_in /projects/d /…" | returns slurm.SUCCESS |
| slurm_bb_job_process("/tmp/s", "1000", "1000", job_info); /tmp/s contains "#!/bin/bash\n#BB_LUA stagein a b" | returns slurm.ERROR; returns "Unknown burst buffer directive 'stagein'" |
| slurm_bb_job_process("/tmp/s", "1000", "1000", job_info); /tmp/s contains "#BB_LUA stage_out /fast" | returns slurm.ERROR; returns "needs 2 argument" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- burst_buffer/lua functions run on the controller as SlurmUser, not on compute nodes and not as the job owner. Paths must be reachable and writable from there.
- slurmctld waits for most of these functions. Long copies belong in data_in and data_out, which run asynchronously.

{% endraw %}
