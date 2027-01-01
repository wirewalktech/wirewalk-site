---
layout: script
title: "Set a default --tmp local disk request"
seo_title: "Set a default --tmp local disk request - Slurm job_submit.lua"
description: "Give every job a small default --tmp so the scheduler avoids nodes whose local disk is nearly full or missing. Jobs that set their own value are left alone."
summary: "Give every job a small default --tmp so the scheduler avoids nodes whose local disk is nearly full or missing. Jobs that set their own value are left alone."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: memory
category_title: "Memory requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-tmp-disk.lua"
download: /assets/slurm-lua/default-tmp-disk.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua set a default --tmp local disk request", "slurm memory requests", "default tmp disk"]
related:
  - { slug: reject-mem-per-cpu-on-gpu-partition, title: "Require --mem-per-gpu or --mem on GPU partitions" }
  - { slug: cap-memory-per-task, title: "Cap memory per task" }
  - { slug: require-memory-request, title: "Require a memory request on every Slurm job" }
  - { slug: cap-mem-per-cpu, title: "Cap memory per CPU on Slurm jobs" }
  - { slug: warn-output-on-node-local-disk, title: "Warn when job output goes to node-local disk" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-tmp-disk.lua](/assets/slurm-lua/default-tmp-disk.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-tmp-disk.lua
  Set a default --tmp local disk request

  Give every job a small default --tmp so the scheduler avoids nodes whose
  local disk is nearly full or missing. Jobs that set their own value are
  left alone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-tmp-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULT_TMP_MB = 1024 -- MB of local scratch every job should be able to count on

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.pn_min_tmp_disk == slurm.NO_VAL then
    job_desc.pn_min_tmp_disk = DEFAULT_TMP_MB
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
| `DEFAULT_TMP_MB` | `1024` | MB of local scratch every job should be able to count on |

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
| a request with nothing set | accepted; pn_min_tmp_disk = 1024 |
| pn_min_tmp_disk = 50000 | accepted; pn_min_tmp_disk = 50000 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs an accurate TmpDisk on every node definition, or nodes will be skipped for no reason.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
