---
layout: script
title: "Remove --spread-job from submissions"
seo_title: "Remove --spread-job from submissions - Slurm job_submit.lua"
description: "Clear the --spread-job flag, which spreads a job over as many nodes as possible. On a shared cluster it fragments every node it touches for little benefit."
summary: "Clear the --spread-job flag, which spreads a job over as many nodes as possible. On a shared cluster it fragments every node it touches for little benefit."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: cpu-tasks
category_title: "CPU, task and node counts"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-spread-job.lua"
download: /assets/slurm-lua/block-spread-job.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua remove --spread-job from submissions", "slurm cpu, task and node counts", "block spread job"]
related:
  - { slug: reject-small-jobs-in-large-partition, title: "Keep small jobs out of the large-job partition" }
  - { slug: strip-socket-core-constraints, title: "Remove socket and core layout constraints" }
  - { slug: reject-contiguous, title: "Reject --contiguous node requests" }
  - { slug: block-core-spec, title: "Block --core-spec and --thread-spec" }
  - { slug: normalize-partition-case, title: "Lowercase partition names in submissions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-spread-job.lua](/assets/slurm-lua/block-spread-job.lua){: .download-link} 50 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-spread-job.lua
  Remove --spread-job from submissions

  Clear the --spread-job flag, which spreads a job over as many nodes as
  possible. On a shared cluster it fragments every node it touches for
  little benefit.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-spread-job/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
local function has_bit(value, bit)
  return math.floor(value / bit) % 2 == 1
end

local function clear_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value - bit end
  return value
end

local function check(job_desc, part_list, uid, job_rec)
  if has_bit(job_desc.bitflags, slurm.SPREAD_JOB) then
    job_desc.bitflags = clear_bit(job_desc.bitflags, slurm.SPREAD_JOB)
    note("--spread-job is not available on this cluster and was ignored.")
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
| bitflags = 256 | accepted; bitflags = 0 |
| bitflags = 768 | accepted; bitflags = 512 |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
