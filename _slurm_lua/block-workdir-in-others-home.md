---
layout: script
title: "Block jobs started from another user's home"
seo_title: "Block jobs started from another user's home (job_submit.lua)"
description: "Reject jobs whose working directory is inside a different user's home directory. Output and core files would land in someone else's quota."
summary: "Reject jobs whose working directory is inside a different user's home directory. Output and core files would land in someone else's quota."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-workdir-in-others-home.lua"
download: /assets/slurm-lua/block-workdir-in-others-home.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block jobs started from another user's home", "slurm output paths and working directories", "block workdir in others home"]
related:
  - { slug: reject-tilde-in-output-path, title: "Reject ~ in output paths" }
  - { slug: reject-shell-variables-in-output-path, title: "Reject shell variables in #SBATCH output paths" }
  - { slug: warn-unknown-filename-patterns, title: "Warn about unknown % patterns in output names" }
  - { slug: warn-output-on-node-local-disk, title: "Warn when job output goes to node-local disk" }
  - { slug: warn-home-mismatch, title: "Warn when HOME does not match the submitting user" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-workdir-in-others-home.lua](/assets/slurm-lua/block-workdir-in-others-home.lua){: .download-link} 42 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-workdir-in-others-home.lua
  Block jobs started from another user's home

  Reject jobs whose working directory is inside a different user's home
  directory. Output and core files would land in someone else's quota.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-workdir-in-others-home/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dir, user = job_desc.work_dir, job_desc.user_name
  if dir == nil or user == nil or uid == 0 then return slurm.SUCCESS end
  local owner = dir:match("^/home/([^/]+)")
  if owner and owner ~= user then
    return reject("%s is %s's home directory. Run from your own space.", dir, owner)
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
| work_dir = "/home/bob/shared"; user_name = "alice" | rejected (slurm.ERROR) |
| work_dir = "/home/alice/x"; user_name = "alice" | accepted |
| work_dir = "/scratch/bob"; user_name = "alice" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
