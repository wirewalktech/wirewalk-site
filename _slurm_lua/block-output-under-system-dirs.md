---
layout: script
title: "Block job I/O paths under system directories"
seo_title: "Block job I/O paths under system directories (job_submit.lua)"
description: "Reject working directories and output paths under system locations such as /etc, /usr or /boot."
summary: "Reject working directories and output paths under system locations such as /etc, /usr or /boot. Always a mistake, and on a misconfigured node potentially a damaging one."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-output-under-system-dirs.lua"
download: /assets/slurm-lua/block-output-under-system-dirs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block job i/o paths under system directories", "slurm output paths and working directories", "block output under system dirs"]
related:
  - { slug: require-stderr-separate-for-arrays, title: "Keep array stderr in per-task files" }
  - { slug: block-output-prefixes, title: "Block job output on forbidden filesystems" }
  - { slug: block-workdir-prefixes, title: "Block jobs started from forbidden directories" }
  - { slug: require-workdir-on-scratch, title: "Require jobs to run from scratch or project space" }
  - { slug: interactive-qos, title: "Put interactive jobs under an interactive QOS" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-output-under-system-dirs.lua](/assets/slurm-lua/block-output-under-system-dirs.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-output-under-system-dirs.lua
  Block job I/O paths under system directories

  Reject working directories and output paths under system locations such as
  /etc, /usr or /boot. Always a mistake, and on a misconfigured node
  potentially a damaging one.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-output-under-system-dirs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SYSTEM = { etc = true, usr = true, boot = true, bin = true, sbin = true, lib = true, lib64 = true, proc = true, sys = true }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.work_dir or "", job_desc.std_out or "", job_desc.std_err or "" }) do
    local top = path:match("^/([^/]+)")
    if top and SYSTEM[top] then
      return reject("/%s is a system directory and cannot be used for job files (%s).", top, path)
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
| `SYSTEM` | `{ etc = true, usr = true, boot = true, bin = true, sbin = t…` |  |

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
| work_dir = "/etc/slurm" | rejected (slurm.ERROR) |
| std_out = "/usr/local/out" | rejected (slurm.ERROR) |
| work_dir = "/scratch/x" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
