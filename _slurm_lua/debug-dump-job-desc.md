---
layout: script
title: "Dump the job request to the log for debugging"
seo_title: "Dump the job request to the log for debugging (job_submit.lua)"
description: "Log the commonly used job_desc fields for submissions from selected users. A debugging aid for writing your own job_submit rules: see exactly what the..."
summary: "Log the commonly used job_desc fields for submissions from selected users. A debugging aid for writing your own job_submit rules: see exactly what the plugin is handed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "debug-dump-job-desc.lua"
download: /assets/slurm-lua/debug-dump-job-desc.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua dump the job request to the log for debugging", "slurm logging and audit", "debug dump job desc"]
related:
  - { slug: stamp-policy-version, title: "Stamp the policy version on every job" }
  - { slug: log-interactive-sessions, title: "Log interactive session requests" }
  - { slug: log-every-submission, title: "Log one line per job submission" }
  - { slug: log-job-modifications, title: "Log who changes which job fields" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download debug-dump-job-desc.lua](/assets/slurm-lua/debug-dump-job-desc.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
--[[
  debug-dump-job-desc.lua
  Dump the job request to the log for debugging

  Log the commonly used job_desc fields for submissions from selected users.
  A debugging aid for writing your own job_submit rules: see exactly what
  the plugin is handed.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/debug-dump-job-desc/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TRACE_USERS = { alice = true } -- users whose submissions are dumped
local FIELDS = { "account", "partition", "qos", "time_limit", "time_min", "num_tasks", "cpus_per_task", "min_cpus",
           "min_nodes", "max_nodes", "ntasks_per_node", "min_mem_per_cpu", "min_mem_per_node", "tres_per_job",
           "tres_per_node", "tres_per_task", "features", "array_inx", "dependency", "reservation", "licenses",
           "shared", "requeue", "nice", "priority", "bitflags", "mail_type", "work_dir", "std_out", "alloc_node" }

local function check(job_desc, part_list, uid, job_rec)
  if not TRACE_USERS[job_desc.user_name or ""] then return slurm.SUCCESS end
  for _, field in ipairs(FIELDS) do
    local value = job_desc[field]
    if type(value) == "number" then
      slurm.log_info("job_desc.%s = %.0f", field, value)
    elseif value ~= nil then
      slurm.log_info("job_desc.%s = %s", field, tostring(value))
    end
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
| `TRACE_USERS` | `{ alice = true }` | users whose submissions are dumped |
| `FIELDS` | `{ "account", "partition", "qos", "time_limit", "time_min", …` |  |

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
| user_name = "alice"; partition = "gpu" | accepted; message contains "job_desc.partition = gpu" |
| user_name = "bob" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Numeric fields that are not set print as 4294967294 (NO_VAL) or 65534 (NO_VAL16). That is what the plugin really receives.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
