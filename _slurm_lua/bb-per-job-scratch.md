---
layout: script
title: "Per-job directory on a fast shared filesystem"
seo_title: "Per-job directory on a fast shared filesystem"
description: "Create a private directory for each job on a fast shared filesystem when the job asks for it with a #BB_LUA line, export its path to the job, and remove..."
summary: "Create a private directory for each job on a fast shared filesystem when the job asks for it with a #BB_LUA line, export its path to the job, and remove it when the job is torn down."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: burst-buffer
category_title: "Burst buffer plugin scripts"
kind_label: "Slurm burst_buffer/lua script"
code_language: lua
filename: "bb-per-job-scratch.lua"
download: /assets/slurm-lua/bb-per-job-scratch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm burst_buffer lua per-job directory on a fast shared filesystem", "slurm burst buffer plugin scripts", "bb per job scratch"]
related:
  - { slug: bb-validate-directives, title: "Validate #BB_LUA directives at submit time" }
  - { slug: bb-stage-in-copy, title: "Stage input data in before a job starts" }
  - { slug: bb-stage-out-copy, title: "Stage results out after a job ends" }
  - { slug: bb-pools-from-df, title: "Report burst buffer pool size from df" }
  - { slug: filesystem-license-from-workdir, title: "Add a filesystem license based on the work directory" }
---
{% raw %}
## Where it runs

This is a `burst_buffer/lua` script. slurmctld calls its `slurm_bb_*` functions at fixed points in a job's life: when the job is submitted, before it starts, and after it ends. The file defines every function the plugin requires; the ones this script does not need simply return success.

## The script

[Download bb-per-job-scratch.lua](/assets/slurm-lua/bb-per-job-scratch.lua){: .download-link} 96 lines, Lua 5.1 to 5.4.

```lua
--[[
  bb-per-job-scratch.lua
  Per-job directory on a fast shared filesystem

  Create a private directory for each job on a fast shared filesystem when
  the job asks for it with a #BB_LUA line, export its path to the job, and
  remove it when the job is torn down.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-per-job-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/fast/bb" -- directory on the fast filesystem, writable by SlurmUser

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

function slurm_bb_job_process(job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_pools()
  return slurm.SUCCESS, '{"pools":[{"id":"scratch","quantity":1000,"granularity":1}]}'
end

function slurm_bb_job_teardown(job_id, job_script, hurry, uid, gid)
  if not safe_id(tostring(job_id)) then return slurm.ERROR, "bad job id" end
  run(string.format("rm -rf --one-file-system %s/%s", ROOT, job_id))
  return slurm.SUCCESS
end

function slurm_bb_setup(job_id, uid, gid, pool, bb_size, job_script, job_info)
  local path = string.format("%s/%s", ROOT, job_id)
  if not safe_id(tostring(job_id)) then return slurm.ERROR, "bad job id" end
  if not run(string.format("mkdir -p -m 0700 %s", path)) then return slurm.ERROR, "cannot create " .. path end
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
  local fh = io.open(path_file, "w")
  if fh == nil then return slurm.ERROR, "cannot write " .. tostring(path_file) end
  fh:write(string.format("BB_SCRATCH=%s/%s\n", ROOT, job_id))
  fh:close()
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
| `ROOT` | `"/fast/bb"` | directory on the fast filesystem, writable by SlurmUser |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `burst_buffer.lua`.
2. Set `BurstBufferType=burst_buffer/lua` in `slurm.conf` and create `burst_buffer.conf` (the default directive prefix is `#BB_LUA`).
3. Restart slurmctld, then check with `scontrol show burstbuffer`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| slurm_bb_setup("55", "1000", "1000", "scratch", "100", "/tmp/script", job_info) | returns slurm.SUCCESS; runs `mkdir -p -m 0700 /fast/bb/55` |
| slurm_bb_paths("55", "/tmp/script", "/tmp/paths", "1000", "1000", job_info) | returns slurm.SUCCESS; writes "BB_SCRATCH=/fast/bb/55" to /tmp/paths |
| slurm_bb_job_teardown("55", "/tmp/script", "false", "1000", "1000") | returns slurm.SUCCESS; runs `rm -rf --one-file-system /fast/bb/55` |
| slurm_bb_job_teardown("55; rm -rf /", "/tmp/script", "false", "1000", "1000") | returns slurm.ERROR; does not run `rm -rf` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- burst_buffer/lua functions run on the controller as SlurmUser, not on compute nodes and not as the job owner. Paths must be reachable and writable from there.
- slurmctld waits for most of these functions. Long copies belong in data_in and data_out, which run asynchronously.
- The directory is created by SlurmUser. Hand ownership to the job user with a setuid helper or an ACL; a plain chown needs root.

{% endraw %}
