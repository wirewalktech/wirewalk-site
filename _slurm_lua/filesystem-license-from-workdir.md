---
layout: script
title: "Add a filesystem license based on the work directory"
seo_title: "Add a filesystem license based on the work directory"
description: "Attach a pseudo-license for whichever filesystem the job runs from. During an outage of one filesystem, only the jobs that use it are held back."
summary: "Attach a pseudo-license for whichever filesystem the job runs from. During an outage of one filesystem, only the jobs that use it are held back."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "filesystem-license-from-workdir.lua"
download: /assets/slurm-lua/filesystem-license-from-workdir.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add a filesystem license based on the work directory", "slurm reservations and licenses", "filesystem license from workdir"]
related:
  - { slug: block-reservation-for-batch-arrays, title: "Keep job arrays out of course reservations" }
  - { slug: cap-job-size-in-reservation, title: "Cap job size inside shared reservations" }
  - { slug: validate-reservation-exists, title: "Reject jobs naming a reservation that does not exist" }
  - { slug: auto-join-user-reservation, title: "Put users into their reservation automatically" }
  - { slug: bb-per-job-scratch, title: "Per-job directory on a fast shared filesystem" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download filesystem-license-from-workdir.lua](/assets/slurm-lua/filesystem-license-from-workdir.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  filesystem-license-from-workdir.lua
  Add a filesystem license based on the work directory

  Attach a pseudo-license for whichever filesystem the job runs from. During
  an outage of one filesystem, only the jobs that use it are held back.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/filesystem-license-from-workdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_PREFIX = { ["/scratch/"] = "fs_scratch", ["/projects/"] = "fs_projects" } -- path prefix -> license

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir or ""
  for prefix, license in pairs(BY_PREFIX) do
    if dir:sub(1, #prefix) == prefix and not (job_desc.licenses or ""):find(license, 1, true) then
      if job_desc.licenses == nil then job_desc.licenses = license .. ":1"
      else job_desc.licenses = job_desc.licenses .. "," .. license .. ":1" end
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
| `BY_PREFIX` | `{ ["/scratch/"] = "fs_scratch", ["/projects/"] = "fs_projec…` | path prefix -> license |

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
| work_dir = "/scratch/alice/r1" | accepted; licenses = "fs_scratch:1" |
| work_dir = "/projects/p"; licenses = "matlab:1" | accepted; licenses = "matlab:1,fs_projects:1" |
| work_dir = "/home/alice" | accepted; licenses left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Only sees the working directory. A job that cd's elsewhere or writes to another filesystem is not covered.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
