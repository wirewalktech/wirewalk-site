---
layout: script
title: "Cap GPU shard requests per job"
seo_title: "Cap GPU shard requests per job - Slurm job_submit.lua"
description: "Limit the number of GPU shards one job may request. Shards are meant for small inference and notebook work; anything larger should take a whole GPU."
summary: "Limit the number of GPU shards one job may request. Shards are meant for small inference and notebook work; anything larger should take a whole GPU."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: gpu
category_title: "GPU requests"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-shard-request.lua"
download: /assets/slurm-lua/cap-shard-request.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap gpu shard requests per job", "slurm gpu requests", "cap shard request"]
related:
  - { slug: set-gpu-bind-closest, title: "Bind tasks to their nearest GPU by default" }
  - { slug: allow-short-cpu-jobs-on-gpu-nodes, title: "Let only short CPU jobs onto GPU partitions" }
  - { slug: reject-gpu-count-zero, title: "Reject GPU requests with a count of zero" }
  - { slug: require-gpu-in-gpu-partition, title: "Require a GPU request in GPU partitions" }
  - { slug: min-memory-floor, title: "Raise tiny memory requests to a floor" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-shard-request.lua](/assets/slurm-lua/cap-shard-request.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-shard-request.lua
  Cap GPU shard requests per job

  Limit the number of GPU shards one job may request. Shards are meant for
  small inference and notebook work; anything larger should take a whole
  GPU.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-shard-request/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_SHARDS = 8 -- per node, per job

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for item in string.gmatch(job_desc.tres_per_node or "", "[^,]+") do
    local n = item:match("^gres/shard[:%w_]-:(%d+)$") or item:match("^gres/shard:(%d+)$")
    if n and tonumber(n) > MAX_SHARDS then
      return reject("%s shards requested; the limit is %d. Ask for a whole GPU instead.", n, MAX_SHARDS)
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
| `MAX_SHARDS` | `8` | per node, per job |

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
| tres_per_node = "gres/shard:64" | rejected (slurm.ERROR) |
| tres_per_node = "gres/shard:4" | accepted |
| tres_per_node = "gres/gpu:1" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
