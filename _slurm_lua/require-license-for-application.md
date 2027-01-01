---
layout: script
title: "Require a license request for licensed software"
seo_title: "Require a license request for licensed software"
description: "Reject batch scripts that run a licensed application without a matching --licenses request, so Slurm can hold the job until a seat is free instead of..."
summary: "Reject batch scripts that run a licensed application without a matching --licenses request, so Slurm can hold the job until a seat is free instead of letting it fail at start."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-license-for-application.lua"
download: /assets/slurm-lua/require-license-for-application.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a license request for licensed software", "slurm reservations and licenses", "require license for application"]
related:
  - { slug: validate-license-names, title: "Reject unknown license names" }
  - { slug: cap-license-count, title: "Cap licenses requested per job" }
  - { slug: add-filesystem-license, title: "Add a filesystem license to every job" }
  - { slug: filesystem-license-from-workdir, title: "Add a filesystem license based on the work directory" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-license-for-application.lua](/assets/slurm-lua/require-license-for-application.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-license-for-application.lua
  Require a license request for licensed software

  Reject batch scripts that run a licensed application without a matching
  --licenses request, so Slurm can hold the job until a seat is free instead
  of letting it fail at start.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-license-for-application/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local APPS = {                         -- license name -> Lua pattern that shows the application is used
  matlab = "%f[%w]matlab%f[%W]",
  ansys  = "%f[%w]fluent%f[%W]",
}

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local have = job_desc.licenses or ""
  for license, pattern in pairs(APPS) do
    if job_desc.script:match(pattern) and not have:find(license, 1, true) then
      return reject("This script runs %s. Add --licenses=%s:1 so the job waits for a free license.", license, license)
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
| `APPS` | `table, see script` | license name -> Lua pattern that shows the application is used |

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
| script = "#!/bin/bash\nmatlab -batch run\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\nmatlab -batch run\n"; licenses = "matlab:1" | accepted |
| script = "#!/bin/bash\npython x.py\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
