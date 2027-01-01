---
layout: script
title: "A commented job_submit.lua starting template"
seo_title: "A commented job_submit.lua starting template"
description: "A minimal job_submit.lua with both required functions, the usual helper for rejecting with a message, and comments on the things that trip people up..."
summary: "A minimal job_submit.lua with both required functions, the usual helper for rejecting with a message, and comments on the things that trip people up: unset values, modify semantics and logging."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: framework
category_title: "Running several rules together"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "job-submit-skeleton.lua"
download: /assets/slurm-lua/job-submit-skeleton.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua a commented job_submit.lua starting template", "slurm running several rules together", "job submit skeleton"]
related:
  - { slug: job-submit-chain, title: "Run several job_submit.lua rule files in order" }
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download job-submit-skeleton.lua](/assets/slurm-lua/job-submit-skeleton.lua){: .download-link} 53 lines, Lua 5.1 to 5.4.

```lua
--[[
  job-submit-skeleton.lua
  A commented job_submit.lua starting template

  A minimal job_submit.lua with both required functions, the usual helper
  for rejecting with a message, and comments on the things that trip people
  up: unset values, modify semantics and logging.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/job-submit-skeleton/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXAMPLE_RULE = true -- set to false to accept everything

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Numeric fields the user did not set are not nil. They hold one of Slurm's
-- markers: slurm.NO_VAL (32-bit fields such as time_limit and min_nodes),
-- slurm.NO_VAL16 (16-bit fields such as cpus_per_task) or slurm.NO_VAL64.
-- String fields that are not set are nil.
local function is_set(value)
  return value ~= nil and value ~= slurm.NO_VAL and value ~= slurm.NO_VAL16 and value ~= slurm.NO_VAL64
end

-- Called for sbatch, salloc and srun allocation requests, inside slurmctld.
-- Return slurm.SUCCESS to accept, slurm.ERROR or a slurm.ESLURM_* code to reject.
function slurm_job_submit(job_desc, part_list, submit_uid)
  if EXAMPLE_RULE and not is_set(job_desc.time_limit) then
    return reject("Please set --time.")
  end
  -- Log with format strings; the log functions call string.format for you.
  slurm.log_debug("job_submit: uid=%d partition=%s", submit_uid, tostring(job_desc.partition))
  return slurm.SUCCESS
end

-- Called for scontrol update and similar changes. job_desc holds only the
-- fields being changed; job_rec is the job as it currently is (read-only).
function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `EXAMPLE_RULE` | `true` | set to false to accept everything |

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
| a request with nothing set | rejected (slurm.ERROR); message contains "Please set --time." |
| time_limit = 10 | accepted |
| time_limit = INFINITE | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

{% endraw %}
