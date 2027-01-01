---
layout: script
title: "Log unusually large job requests"
seo_title: "Log unusually large job requests - Slurm job_submit.lua"
description: "Log a warning line whenever a submission exceeds CPU, node or GPU thresholds, so operators see big requests arrive without watching the queue."
summary: "Log a warning line whenever a submission exceeds CPU, node or GPU thresholds, so operators see big requests arrive without watching the queue."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "log-large-requests.lua"
download: /assets/slurm-lua/log-large-requests.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua log unusually large job requests", "slurm logging and audit", "log large requests"]
related:
  - { slug: submission-counters, title: "Count submissions per user and log totals" }
  - { slug: debug-dump-job-desc, title: "Dump the job request to the log for debugging" }
  - { slug: stamp-policy-version, title: "Stamp the policy version on every job" }
  - { slug: log-interactive-sessions, title: "Log interactive session requests" }
  - { slug: cli-warn-large-request, title: "Ask users to double-check very large requests" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download log-large-requests.lua](/assets/slurm-lua/log-large-requests.lua){: .download-link} 78 lines, Lua 5.1 to 5.4.

```lua
--[[
  log-large-requests.lua
  Log unusually large job requests

  Log a warning line whenever a submission exceeds CPU, node or GPU
  thresholds, so operators see big requests arrive without watching the
  queue.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-large-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BIG_CPUS = 2000
local BIG_NODES = 32
local BIG_GPUS = 8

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

-- Best estimate of CPUs requested: the larger of --mincpus style min_cpus
-- and ntasks * cpus-per-task.
local function cpu_count(job_desc)
  local tasks, cpt, minc = job_desc.num_tasks, job_desc.cpus_per_task, job_desc.min_cpus
  if tasks == nil or tasks == slurm.NO_VAL or tasks == 0 then tasks = 1 end
  if cpt == nil or cpt == slurm.NO_VAL16 or cpt == 0 then cpt = 1 end
  if minc == nil or minc == slurm.NO_VAL then minc = 1 end
  return math.max(minc, tasks * cpt)
end

-- Minimum node count requested, defaulting to 1.
local function node_count(job_desc)
  local n = job_desc.min_nodes
  if n == nil or n == slurm.NO_VAL or n == 0 then return 1 end
  return n
end

local function check(job_desc, part_list, uid, job_rec)
  local cpus, nodes, gpus = cpu_count(job_desc), node_count(job_desc), gpu_count(job_desc)
  if cpus >= BIG_CPUS or nodes >= BIG_NODES or gpus >= BIG_GPUS then
    slurm.log_info("job_submit: LARGE request user=%s cpus=%d nodes=%d gpus=%d partition=%s",
                   tostring(job_desc.user_name), cpus, nodes, gpus, tostring(job_desc.partition))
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

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BIG_CPUS` | `2000` |  |
| `BIG_NODES` | `32` |  |
| `BIG_GPUS` | `8` |  |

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
| min_nodes = 64; user_name = "alice" | accepted; message contains "LARGE request user=alice cpus=1 nodes=64" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
