---
layout: script
title: "Stage results out after a job ends"
seo_title: "Stage results out after a job ends - Slurm burst_buffer.lua"
description: "Copy results from fast storage back to project space after the job finishes, driven by '#BB_LUA stage_out SRC DST' lines."
summary: "Copy results from fast storage back to project space after the job finishes, driven by '#BB_LUA stage_out SRC DST' lines. The compute nodes are released while the copy runs."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: burst-buffer
category_title: "Burst buffer plugin scripts"
kind_label: "Slurm burst_buffer/lua script"
code_language: lua
filename: "bb-stage-out-copy.lua"
download: /assets/slurm-lua/bb-stage-out-copy.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm burst_buffer lua stage results out after a job ends", "slurm burst buffer plugin scripts", "bb stage out copy"]
related:
  - { slug: bb-pools-from-df, title: "Report burst buffer pool size from df" }
  - { slug: bb-status-report, title: "Answer scontrol show bbstat with usage per job" }
  - { slug: bb-log-all-stages, title: "Log every burst buffer stage with its arguments" }
  - { slug: bb-per-job-scratch, title: "Per-job directory on a fast shared filesystem" }
  - { slug: warn-late-sbatch-directives, title: "Warn about #SBATCH lines after the first command" }
---
{% raw %}
## Where it runs

This is a `burst_buffer/lua` script. slurmctld calls its `slurm_bb_*` functions at fixed points in a job's life: when the job is submitted, before it starts, and after it ends. The file defines every function the plugin requires; the ones this script does not need simply return success.

## The script

[Download bb-stage-out-copy.lua](/assets/slurm-lua/bb-stage-out-copy.lua){: .download-link} 101 lines, Lua 5.1 to 5.4.

```lua
--[[
  bb-stage-out-copy.lua
  Stage results out after a job ends

  Copy results from fast storage back to project space after the job
  finishes, driven by '#BB_LUA stage_out SRC DST' lines. The compute nodes
  are released while the copy runs.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-stage-out-copy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED_PREFIXES = { "/projects/", "/fast/bb/" }

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local function allowed(path)
  if path:find("'", 1, true) or path:find("..", 1, true) then return false end
  for _, prefix in ipairs(ALLOWED_PREFIXES) do
    if path:sub(1, #prefix) == prefix then return true end
  end
  return false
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
  local fh = io.open(job_script, "r")
  if fh == nil then return slurm.ERROR, "cannot read job script" end
  local failed = nil
  for line in fh:lines() do
    local src, dst = line:match("^#BB_LUA%s+stage_out%s+(%S+)%s+(%S+)")
    if src ~= nil and allowed(src) and allowed(dst) then
      if not run(string.format("rsync -a -- '%s' '%s'", src, dst)) then failed = src end
    end
  end
  fh:close()
  if failed then return slurm.ERROR, "stage_out failed for " .. failed end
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
| `ALLOWED_PREFIXES` | `{ "/projects/", "/fast/bb/" }` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller and name it `burst_buffer.lua`.
2. Set `BurstBufferType=burst_buffer/lua` in `slurm.conf` and create `burst_buffer.conf` (the default directive prefix is `#BB_LUA`).
3. Restart slurmctld, then check with `scontrol show burstbuffer`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| slurm_bb_data_out("55", "/tmp/s", "1000", "1000", job_info); /tmp/s contains "#BB_LUA stage_out /fast/bb/55/out /projects…" | returns slurm.SUCCESS; runs `rsync -a -- '/fast/bb/55/out' '/projects/p1/results/'` |
| slurm_bb_data_out("55", "/tmp/s", "1000", "1000", job_info); `rsync` exits 1; /tmp/s contains "#BB_LUA stage_out /fast/bb/55/out /projects…" | returns slurm.ERROR |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- burst_buffer/lua functions run on the controller as SlurmUser, not on compute nodes and not as the job owner. Paths must be reachable and writable from there.
- slurmctld waits for most of these functions. Long copies belong in data_in and data_out, which run asynchronously.
- A failed stage-out leaves the job in a stage-out failure state until an administrator clears it. That is deliberate: the data is still on the fast tier.

{% endraw %}
