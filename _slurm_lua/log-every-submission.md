---
layout: script
title: "Log one line per job submission"
seo_title: "Log one line per job submission - Slurm job_submit.lua"
description: "Write a compact line to the slurmctld log for every submission: user, account, partition, size and time limit."
summary: "Write a compact line to the slurmctld log for every submission: user, account, partition, size and time limit. Enough to answer who submitted what and when without accounting."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "log-every-submission.lua"
download: /assets/slurm-lua/log-every-submission.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua log one line per job submission", "slurm logging and audit", "log every submission"]
related:
  - { slug: log-job-modifications, title: "Log who changes which job fields" }
  - { slug: tag-admin-comment-submit-host, title: "Record the submit host in the admin comment" }
  - { slug: log-script-checksum, title: "Log a checksum of each batch script" }
  - { slug: log-gpu-requests, title: "Log every GPU request" }
  - { slug: cli-syslog-submissions, title: "Send a syslog line for every client submission" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download log-every-submission.lua](/assets/slurm-lua/log-every-submission.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  log-every-submission.lua
  Log one line per job submission

  Write a compact line to the slurmctld log for every submission: user,
  account, partition, size and time limit. Enough to answer who submitted
  what and when without accounting.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-every-submission/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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
  local t = job_desc.time_limit
  local limit = "unset"
  if t == slurm.INFINITE then limit = "unlimited" elseif t ~= slurm.NO_VAL then limit = string.format("%d", t) end
  slurm.log_info("job_submit: user=%s uid=%d account=%s partition=%s qos=%s cpus=%d nodes=%d time=%s name=%s host=%s batch=%s",
                 tostring(job_desc.user_name), uid, tostring(job_desc.account), tostring(job_desc.partition), tostring(job_desc.qos),
                 cpu_count(job_desc), node_count(job_desc), limit, tostring(job_desc.name), tostring(job_desc.alloc_node),
                 tostring(job_desc.script ~= nil))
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
| user_name = "alice"; time_limit = 60; partition = "gpu" | accepted; message contains "user=alice uid=1000 account=nil partition=gpu" |
| time_limit = INFINITE | accepted; message contains "time=unlimited" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
