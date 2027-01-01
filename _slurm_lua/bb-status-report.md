---
layout: script
title: "Answer scontrol show bbstat with usage per job"
seo_title: "Answer scontrol show bbstat with usage per job"
description: "Implement the status hook so that 'scontrol show bbstat' prints the size of each job's directory on the fast tier. A quick way to see who is using the space."
summary: "Implement the status hook so that 'scontrol show bbstat' prints the size of each job's directory on the fast tier. A quick way to see who is using the space."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: burst-buffer
category_title: "Burst buffer plugin scripts"
kind_label: "Slurm burst_buffer/lua script"
code_language: lua
filename: "bb-status-report.lua"
download: /assets/slurm-lua/bb-status-report.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm burst_buffer lua answer scontrol show bbstat with usage per job", "slurm burst buffer plugin scripts", "bb status report"]
related:
  - { slug: bb-log-all-stages, title: "Log every burst buffer stage with its arguments" }
  - { slug: bb-per-job-scratch, title: "Per-job directory on a fast shared filesystem" }
  - { slug: bb-validate-directives, title: "Validate #BB_LUA directives at submit time" }
  - { slug: bb-stage-in-copy, title: "Stage input data in before a job starts" }
  - { slug: show-notice-from-file, title: "Show a site notice on every submission" }
---
{% raw %}
## Where it runs

This is a `burst_buffer/lua` script. slurmctld calls its `slurm_bb_*` functions at fixed points in a job's life: when the job is submitted, before it starts, and after it ends. The file defines every function the plugin requires; the ones this script does not need simply return success.

## The script

[Download bb-status-report.lua](/assets/slurm-lua/bb-status-report.lua){: .download-link} 86 lines, Lua 5.1 to 5.4.

```lua
--[[
  bb-status-report.lua
  Answer scontrol show bbstat with usage per job

  Implement the status hook so that 'scontrol show bbstat' prints the size
  of each job's directory on the fast tier. A quick way to see who is using
  the space.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-status-report/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/fast/bb"
local MAX_ROWS = 20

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
  local out = sh(string.format("du -sm %s/* | sort -rn | head -n %d", ROOT, MAX_ROWS))
  if out == "" then return slurm.SUCCESS, "No burst buffer directories in use.\n" end
  return slurm.SUCCESS, "MB\tDirectory\n" .. out .. "\n"
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ROOT` | `"/fast/bb"` |  |
| `MAX_ROWS` | `20` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `burst_buffer.lua`.
2. Set `BurstBufferType=burst_buffer/lua` in `slurm.conf` and create `burst_buffer.conf` (the default directive prefix is `#BB_LUA`).
3. Restart slurmctld, then check with `scontrol show burstbuffer`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| slurm_bb_get_status("1000", "1000"); `du -sm /fast/bb/*` prints "5120	/fast/bb/55" | returns slurm.SUCCESS; returns "5120	/fast/bb/55" |
| slurm_bb_get_status("1000", "1000") | returns slurm.SUCCESS; returns "No burst buffer directories" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- burst_buffer/lua functions run on the controller as SlurmUser, not on compute nodes and not as the job owner. Paths must be reachable and writable from there.
- slurmctld waits for most of these functions. Long copies belong in data_in and data_out, which run asynchronously.

{% endraw %}
