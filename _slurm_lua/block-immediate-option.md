---
layout: script
title: "Block --immediate on batch partitions"
seo_title: "Block --immediate on batch partitions - Slurm job_submit.lua"
description: "Reject --immediate outside the interactive partition. The option cancels the request unless nodes are free right now and is often used in polling loops..."
summary: "Reject --immediate outside the interactive partition. The option cancels the request unless nodes are free right now and is often used in polling loops that hammer the controller."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-immediate-option.lua"
download: /assets/slurm-lua/block-immediate-option.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block --immediate on batch partitions", "slurm containers, burst buffers and special flags", "block immediate option"]
related:
  - { slug: block-acctg-freq, title: "Block user changes to accounting sample rates" }
  - { slug: cap-het-job-components, title: "Limit the number of heterogeneous job components" }
  - { slug: block-mcs-label, title: "Block user-supplied MCS labels" }
  - { slug: block-reboot-flag, title: "Block --reboot for ordinary users" }
  - { slug: block-interactive-in-batch-partitions, title: "Block interactive jobs in batch-only partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-immediate-option.lua](/assets/slurm-lua/block-immediate-option.lua){: .download-link} 52 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-immediate-option.lua
  Block --immediate on batch partitions

  Reject --immediate outside the interactive partition. The option cancels
  the request unless nodes are free right now and is often used in polling
  loops that hammer the controller.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-immediate-option/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local IMMEDIATE_OK_PARTITION = "debug"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- True when the request names the given partition (alone or in a list).
local function in_partition(job_desc, wanted)
  if job_desc.partition == nil then return false end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    if name == wanted then return true end
  end
  return false
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.immediate ~= 0 and not in_partition(job_desc, IMMEDIATE_OK_PARTITION) then
    return reject("--immediate is only available in partition %s.", IMMEDIATE_OK_PARTITION)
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
| `IMMEDIATE_OK_PARTITION` | `"debug"` |  |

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
| immediate = 1 | rejected (slurm.ERROR) |
| immediate = 1; partition = "debug" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
