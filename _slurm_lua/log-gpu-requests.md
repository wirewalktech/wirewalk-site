---
layout: script
title: "Log every GPU request"
seo_title: "Log every GPU request - Slurm job_submit.lua"
description: "Write a log line for each job that requests GPUs, with the model, count, account and time limit."
summary: "Write a log line for each job that requests GPUs, with the model, count, account and time limit. Gives a demand record that is independent of what was eventually allocated."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "log-gpu-requests.lua"
download: /assets/slurm-lua/log-gpu-requests.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua log every gpu request", "slurm logging and audit", "log gpu requests"]
related:
  - { slug: record-original-request, title: "Keep the original request in the admin comment" }
  - { slug: log-submissions-to-jsonl, title: "Append submissions to a JSON lines file" }
  - { slug: log-large-requests, title: "Log unusually large job requests" }
  - { slug: submission-counters, title: "Count submissions per user and log totals" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download log-gpu-requests.lua](/assets/slurm-lua/log-gpu-requests.lua){: .download-link} 75 lines, Lua 5.1 to 5.4.

```lua
--[[
  log-gpu-requests.lua
  Log every GPU request

  Write a log line for each job that requests GPUs, with the model, count,
  account and time limit. Gives a demand record that is independent of what
  was eventually allocated.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-gpu-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Count GPUs in one TRES string such as "gres/gpu:2" or "gres/gpu:a100:4,gres/tmp:1".
local function gpus_in(tres)
  local total = 0
  if tres == nil then return 0 end
  for item in string.gmatch(tres, "[^,]+") do
    if item:match("^gres/gpu") or item:match("^gpu") then
      total = total + (tonumber(item:match("[:=](%d+)$")) or 1)
    end
  end
  return total
end

-- GPUs requested per node, per job, per task or per socket, whichever the
-- user used. Returns 0 for a CPU-only job. The figure is per unit, not a
-- job total.
local function gpu_count(job_desc)
  return math.max(gpus_in(job_desc.tres_per_node), gpus_in(job_desc.tres_per_job),
                  gpus_in(job_desc.tres_per_task), gpus_in(job_desc.tres_per_socket))
end

-- GPU model named in the request ("a100" in "gres/gpu:a100:2"), or nil.
local function gpu_type(job_desc)
  local fields = { job_desc.tres_per_node, job_desc.tres_per_job,
                   job_desc.tres_per_task, job_desc.tres_per_socket }
  for i = 1, 4 do
    local tres = fields[i]
    if tres ~= nil then
      for item in string.gmatch(tres, "[^,]+") do
        local t = item:match("^gres/gpu:([%a_][%w_%-]*)") or item:match("^gpu:([%a_][%w_%-]*)")
        if t then return t end
      end
    end
  end
  return nil
end

local function check(job_desc, part_list, uid, job_rec)
  local gpus = gpu_count(job_desc)
  if gpus > 0 then
    local t = job_desc.time_limit
    slurm.log_info("gpu_request: user=%s account=%s gpus=%d type=%s partition=%s time=%s",
                   tostring(job_desc.user_name), tostring(job_desc.account or job_desc.default_account), gpus,
                   gpu_type(job_desc) or "any", tostring(job_desc.partition),
                   (t == slurm.NO_VAL or t == slurm.INFINITE) and "none" or string.format("%d", t))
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
| tres_per_job = "gres/gpu:a100:4"; time_limit = 60; user_name = "alice" | accepted; message contains "gpus=4 type=a100" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
