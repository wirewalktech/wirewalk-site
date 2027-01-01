---
layout: script
title: "Log every burst buffer stage with its arguments"
seo_title: "Log every burst buffer stage with its arguments"
description: "A skeleton burst_buffer.lua that implements every required function, logs each call with its arguments and returns success."
summary: "A skeleton burst_buffer.lua that implements every required function, logs each call with its arguments and returns success. The starting point for writing or debugging your own."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: burst-buffer
category_title: "Burst buffer plugin scripts"
kind_label: "Slurm burst_buffer/lua script"
code_language: lua
filename: "bb-log-all-stages.lua"
download: /assets/slurm-lua/bb-log-all-stages.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm burst_buffer lua log every burst buffer stage with its arguments", "slurm burst buffer plugin scripts", "bb log all stages"]
related:
  - { slug: bb-per-job-scratch, title: "Per-job directory on a fast shared filesystem" }
  - { slug: bb-validate-directives, title: "Validate #BB_LUA directives at submit time" }
  - { slug: bb-stage-in-copy, title: "Stage input data in before a job starts" }
  - { slug: bb-stage-out-copy, title: "Stage results out after a job ends" }
  - { slug: block-burst-buffer-requests, title: "Restrict burst buffer requests to approved accounts" }
---
{% raw %}
## Where it runs

This is a `burst_buffer/lua` script. slurmctld calls its `slurm_bb_*` functions at fixed points in a job's life: when the job is submitted, before it starts, and after it ends. The file defines every function the plugin requires; the ones this script does not need simply return success.

## The script

[Download bb-log-all-stages.lua](/assets/slurm-lua/bb-log-all-stages.lua){: .download-link} 84 lines, Lua 5.1 to 5.4.

```lua
--[[
  bb-log-all-stages.lua
  Log every burst buffer stage with its arguments

  A skeleton burst_buffer.lua that implements every required function, logs
  each call with its arguments and returns success. The starting point for
  writing or debugging your own.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-log-all-stages/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_bb_job_process(job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_job_process", table.concat({ tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_pools()
  slurm.log_info("%s: %s", "slurm_bb_pools", table.concat({  }, " "))
  return slurm.SUCCESS, '{"pools":[{"id":"test","quantity":100,"granularity":1}]}'
end

function slurm_bb_job_teardown(job_id, job_script, hurry, uid, gid)
  slurm.log_info("%s: %s", "slurm_bb_job_teardown", table.concat({ tostring(job_id), tostring(job_script), tostring(hurry), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_setup(job_id, uid, gid, pool, bb_size, job_script, job_info)
  slurm.log_info("%s: %s", "slurm_bb_setup", table.concat({ tostring(job_id), tostring(uid), tostring(gid), tostring(pool), tostring(bb_size), tostring(job_script) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_data_in(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_data_in", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_test_data_in(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_test_data_in", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_real_size(job_id, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_real_size", table.concat({ tostring(job_id), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_paths(job_id, job_script, path_file, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_paths", table.concat({ tostring(job_id), tostring(job_script), tostring(path_file), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_pre_run(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_pre_run", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_post_run(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_post_run", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_data_out(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_data_out", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_test_data_out(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_test_data_out", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_get_status(uid, gid, ...)
  slurm.log_info("%s: %s", "slurm_bb_get_status", table.concat({ tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS, "ok\n"
end

return slurm.SUCCESS
```

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `burst_buffer.lua`.
2. Set `BurstBufferType=burst_buffer/lua` in `slurm.conf` and create `burst_buffer.conf` (the default directive prefix is `#BB_LUA`).
3. Restart slurmctld, then check with `scontrol show burstbuffer`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| slurm_bb_setup("55", "1000", "1000", "test", "10", "/tmp/s", job_info) | returns slurm.SUCCESS; message contains "slurm_bb_setup: 55 1000 1000 test 10 /tmp/s" |
| slurm_bb_pools() | returns slurm.SUCCESS; returns ""pools"" |
| slurm_bb_pre_run("55", "/tmp/s", "1000", "1000", job_info) | returns slurm.SUCCESS; message contains "slurm_bb_pre_run: 55 /tmp/s 1000 1000" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- burst_buffer/lua functions run on the controller as SlurmUser, not on compute nodes and not as the job owner. Paths must be reachable and writable from there.
- slurmctld waits for most of these functions. Long copies belong in data_in and data_out, which run asynchronously.

{% endraw %}
