---
layout: script
title: "Block --clusters on single-cluster sites"
seo_title: "Block --clusters on single-cluster sites (job_submit.lua)"
description: "Reject --clusters (-M). On a site with one cluster it comes from copied scripts and produces a confusing error about an unknown cluster name."
summary: "Reject --clusters (-M). On a site with one cluster it comes from copied scripts and produces a confusing error about an unknown cluster name."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-clusters-option.lua"
download: /assets/slurm-lua/block-clusters-option.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block --clusters on single-cluster sites", "slurm containers, burst buffers and special flags", "block clusters option"]
related:
  - { slug: block-delay-boot, title: "Block --delay-boot requests" }
  - { slug: block-network-option, title: "Block the --network option" }
  - { slug: restrict-scrontab-jobs, title: "Keep scrontab jobs small and short" }
  - { slug: block-het-jobs, title: "Block heterogeneous jobs" }
  - { slug: cap-time-limit, title: "Cap Slurm job time limits cluster-wide" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-clusters-option.lua](/assets/slurm-lua/block-clusters-option.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-clusters-option.lua
  Block --clusters on single-cluster sites

  Reject --clusters (-M). On a site with one cluster it comes from copied
  scripts and produces a confusing error about an unknown cluster name.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-clusters-option/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.clusters ~= nil and job_desc.clusters ~= slurm.CLUSTER_NAME then
    return reject("--clusters=%s is not valid here; this cluster is %s. Remove the option.", job_desc.clusters, slurm.CLUSTER_NAME)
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
| clusters = "othersite" | rejected (slurm.ERROR) |
| clusters = "cluster" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- slurm.CLUSTER_NAME is available in recent Slurm releases only. Replace it with a string constant on older ones.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
