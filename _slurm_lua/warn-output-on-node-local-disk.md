---
layout: script
title: "Warn when job output goes to node-local disk"
seo_title: "Warn when job output goes to node-local disk (job_submit.lua)"
description: "Tell the user when stdout is written under a node-local path. The file ends up on whichever compute node ran the job and is usually deleted by the epilog."
summary: "Tell the user when stdout is written under a node-local path. The file ends up on whichever compute node ran the job and is usually deleted by the epilog."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-output-on-node-local-disk.lua"
download: /assets/slurm-lua/warn-output-on-node-local-disk.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn when job output goes to node-local disk", "slurm output paths and working directories", "warn output on node local disk"]
related:
  - { slug: block-output-under-system-dirs, title: "Block job I/O paths under system directories" }
  - { slug: require-stderr-separate-for-arrays, title: "Keep array stderr in per-task files" }
  - { slug: block-output-prefixes, title: "Block job output on forbidden filesystems" }
  - { slug: block-workdir-prefixes, title: "Block jobs started from forbidden directories" }
  - { slug: epilog-drain-on-full-disk, title: "Drain the node if local disk is full after a job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-output-on-node-local-disk.lua](/assets/slurm-lua/warn-output-on-node-local-disk.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-output-on-node-local-disk.lua
  Warn when job output goes to node-local disk

  Tell the user when stdout is written under a node-local path. The file
  ends up on whichever compute node ran the job and is usually deleted by
  the epilog.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-output-on-node-local-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOCAL = { "/local/", "/localscratch/", "/mnt/nvme/" }

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local out = job_desc.std_out or ""
  for _, prefix in ipairs(LOCAL) do
    if out:sub(1, #prefix) == prefix then
      note("%s is on the compute node's local disk. You will not see that file from the login node.", out)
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
| `LOCAL` | `{ "/local/", "/localscratch/", "/mnt/nvme/" }` |  |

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
| std_out = "/local/out.log" | accepted; message contains "local disk" |
| std_out = "/scratch/out.log" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
