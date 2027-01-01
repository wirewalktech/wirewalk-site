---
layout: script
title: "Report burst buffer pool size from df"
seo_title: "Report burst buffer pool size from df - Slurm burst_buffer.lua"
description: "Build the pool description Slurm asks for from the real free space of the fast filesystem, instead of a hard-coded number that drifts away from reality."
summary: "Build the pool description Slurm asks for from the real free space of the fast filesystem, instead of a hard-coded number that drifts away from reality."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: burst-buffer
category_title: "Burst buffer plugin scripts"
kind_label: "Slurm burst_buffer/lua script"
code_language: lua
filename: "bb-pools-from-df.lua"
download: /assets/slurm-lua/bb-pools-from-df.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm burst_buffer lua report burst buffer pool size from df", "slurm burst buffer plugin scripts", "bb pools from df"]
related:
  - { slug: bb-status-report, title: "Answer scontrol show bbstat with usage per job" }
  - { slug: bb-log-all-stages, title: "Log every burst buffer stage with its arguments" }
  - { slug: bb-per-job-scratch, title: "Per-job directory on a fast shared filesystem" }
  - { slug: bb-validate-directives, title: "Validate #BB_LUA directives at submit time" }
  - { slug: block-burst-buffer-requests, title: "Restrict burst buffer requests to approved accounts" }
---
{% raw %}
## Where it runs

This is a `burst_buffer/lua` script. slurmctld calls its `slurm_bb_*` functions at fixed points in a job's life: when the job is submitted, before it starts, and after it ends. The file defines every function the plugin requires; the ones this script does not need simply return success.

## The script

[Download bb-pools-from-df.lua](/assets/slurm-lua/bb-pools-from-df.lua){: .download-link} 87 lines, Lua 5.1 to 5.4.

```lua
--[[
  bb-pools-from-df.lua
  Report burst buffer pool size from df

  Build the pool description Slurm asks for from the real free space of the
  fast filesystem, instead of a hard-coded number that drifts away from
  reality.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-pools-from-df/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MOUNT = "/fast" -- filesystem backing the pool
local POOL_NAME = "fast"
local GRANULARITY_GB = 1

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

function slurm_bb_job_process(job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_pools()
  local total_kb = tonumber(sh(string.format("df -Pk %s | awk 'NR==2 {print $2}'", MOUNT))) or 0
  local total_gb = math.floor(total_kb / 1024 / 1024)
  return slurm.SUCCESS, string.format('{"pools":[{"id":"%s","quantity":%d,"granularity":%d}]}', POOL_NAME, total_gb, GRANULARITY_GB)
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
| `MOUNT` | `"/fast"` | filesystem backing the pool |
| `POOL_NAME` | `"fast"` |  |
| `GRANULARITY_GB` | `1` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `burst_buffer.lua`.
2. Set `BurstBufferType=burst_buffer/lua` in `slurm.conf` and create `burst_buffer.conf` (the default directive prefix is `#BB_LUA`).
3. Restart slurmctld, then check with `scontrol show burstbuffer`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| slurm_bb_pools(); `df -Pk /fast` prints "209715200" | returns slurm.SUCCESS; returns "{"pools":[{"id":"fast","quantity":200,"granularity":1}]}" |
| slurm_bb_pools() | returns slurm.SUCCESS; returns ""quantity":0" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- burst_buffer/lua functions run on the controller as SlurmUser, not on compute nodes and not as the job owner. Paths must be reachable and writable from there.
- slurmctld waits for most of these functions. Long copies belong in data_in and data_out, which run asynchronously.

{% endraw %}
