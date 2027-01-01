---
layout: script
title: "Append submissions to a JSON lines file"
seo_title: "Append submissions to a JSON lines file - Slurm job_submit.lua"
description: "Append one JSON object per submission to a local file for ingestion by a log shipper. Gives dashboards a submission stream without parsing slurmctld.log."
summary: "Append one JSON object per submission to a local file for ingestion by a log shipper. Gives dashboards a submission stream without parsing slurmctld.log."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "log-submissions-to-jsonl.lua"
download: /assets/slurm-lua/log-submissions-to-jsonl.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua append submissions to a json lines file", "slurm logging and audit", "log submissions to jsonl"]
related:
  - { slug: log-large-requests, title: "Log unusually large job requests" }
  - { slug: submission-counters, title: "Count submissions per user and log totals" }
  - { slug: debug-dump-job-desc, title: "Dump the job request to the log for debugging" }
  - { slug: stamp-policy-version, title: "Stamp the policy version on every job" }
  - { slug: deny-user-list, title: "Reject submissions from users in a deny file" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download log-submissions-to-jsonl.lua](/assets/slurm-lua/log-submissions-to-jsonl.lua){: .download-link} 81 lines, Lua 5.1 to 5.4.

```lua
--[[
  log-submissions-to-jsonl.lua
  Append submissions to a JSON lines file

  Append one JSON object per submission to a local file for ingestion by a
  log shipper. Gives dashboards a submission stream without parsing
  slurmctld.log.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-submissions-to-jsonl/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/submissions.jsonl" -- local disk, rotated by logrotate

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
  local function q(v)
    if v == nil then return "null" end
    return '"' .. tostring(v):gsub('[%c"\\]', "_") .. '"'
  end
  local fh = io.open(LOG_FILE, "a")
  if fh == nil then return slurm.SUCCESS end
  fh:write(string.format('{"ts":%d,"user":%s,"account":%s,"partition":%s,"qos":%s,"cpus":%d,"nodes":%d,"gpus":%d,"batch":%s}\n',
                         os.time(), q(job_desc.user_name), q(job_desc.account), q(job_desc.partition), q(job_desc.qos),
                         cpu_count(job_desc), node_count(job_desc), gpu_count(job_desc), tostring(job_desc.script ~= nil)))
  fh:close()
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
| `LOG_FILE` | `"/var/log/slurm/submissions.jsonl"` | local disk, rotated by logrotate |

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
| user_name = "alice"; partition = "gpu"; tres_per_job = "gres/gpu:2" | accepted; writes ""user":"alice","account":null,"partition":"gpu","qos":null,"cpus":1,"…" to /var/log/slurm/submissions.jsonl |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A file write on every submission happens inside slurmctld. Keep the file on fast local disk and never on a network filesystem.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
