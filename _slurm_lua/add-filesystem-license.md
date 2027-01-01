---
layout: script
title: "Add a filesystem license to every job"
seo_title: "Add a filesystem license to every job - Slurm job_submit.lua"
description: "Attach a pseudo-license for the scratch filesystem to every job. Setting that license count to zero then holds all new job starts during a storage outage..."
summary: "Attach a pseudo-license for the scratch filesystem to every job. Setting that license count to zero then holds all new job starts during a storage outage without draining nodes."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "add-filesystem-license.lua"
download: /assets/slurm-lua/add-filesystem-license.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua add a filesystem license to every job", "slurm reservations and licenses", "add filesystem license"]
related:
  - { slug: filesystem-license-from-workdir, title: "Add a filesystem license based on the work directory" }
  - { slug: block-reservation-for-batch-arrays, title: "Keep job arrays out of course reservations" }
  - { slug: cap-job-size-in-reservation, title: "Cap job size inside shared reservations" }
  - { slug: validate-reservation-exists, title: "Reject jobs naming a reservation that does not exist" }
  - { slug: bb-per-job-scratch, title: "Per-job directory on a fast shared filesystem" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download add-filesystem-license.lua](/assets/slurm-lua/add-filesystem-license.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  add-filesystem-license.lua
  Add a filesystem license to every job

  Attach a pseudo-license for the scratch filesystem to every job. Setting
  that license count to zero then holds all new job starts during a storage
  outage without draining nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/add-filesystem-license/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FS_LICENSE = "scratch" -- define it in slurm.conf, e.g. Licenses=scratch:100000

local function check(job_desc, part_list, uid, job_rec)
  local have = job_desc.licenses
  if have == nil then
    job_desc.licenses = FS_LICENSE .. ":1"
  elseif not have:find(FS_LICENSE, 1, true) then
    job_desc.licenses = have .. "," .. FS_LICENSE .. ":1"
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
| `FS_LICENSE` | `"scratch"` | define it in slurm.conf, e.g. Licenses=scratch:100000 |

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
| a request with nothing set | accepted; licenses = "scratch:1" |
| licenses = "matlab:1" | accepted; licenses = "matlab:1,scratch:1" |
| licenses = "scratch:1" | accepted; licenses = "scratch:1" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The license total must be larger than the number of jobs that can ever run at once.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
