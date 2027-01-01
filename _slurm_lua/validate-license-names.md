---
layout: script
title: "Reject unknown license names"
seo_title: "Reject unknown license names - Slurm job_submit.lua"
description: "Check --licenses against the names configured on the cluster and list the valid ones on a mismatch. The stock error is a bare invalid license specification."
summary: "Check --licenses against the names configured on the cluster and list the valid ones on a mismatch. The stock error is a bare invalid license specification."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: reservations-licenses
category_title: "Reservations and licenses"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "validate-license-names.lua"
download: /assets/slurm-lua/validate-license-names.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject unknown license names", "slurm reservations and licenses", "validate license names"]
related:
  - { slug: cap-license-count, title: "Cap licenses requested per job" }
  - { slug: add-filesystem-license, title: "Add a filesystem license to every job" }
  - { slug: filesystem-license-from-workdir, title: "Add a filesystem license based on the work directory" }
  - { slug: block-reservation-for-batch-arrays, title: "Keep job arrays out of course reservations" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download validate-license-names.lua](/assets/slurm-lua/validate-license-names.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  validate-license-names.lua
  Reject unknown license names

  Check --licenses against the names configured on the cluster and list the
  valid ones on a mismatch. The stock error is a bare invalid license
  specification.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-license-names/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KNOWN = { matlab = true, ansys = true, comsol = true }
local KNOWN_NAMES = "ansys, comsol, matlab"

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.licenses
  if want == nil then return slurm.SUCCESS end
  for item in want:gmatch("[^,;|]+") do
    local name = item:match("^([^:@=]+)")
    if name and not KNOWN[name] then
      return reject_with(slurm.ESLURM_INVALID_LICENSES, "Unknown license '%s'. Available: %s.", name, KNOWN_NAMES)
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
| `KNOWN` | `{ matlab = true, ansys = true, comsol = true }` |  |
| `KNOWN_NAMES` | `"ansys, comsol, matlab"` |  |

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
| licenses = "matlb:1" | rejected (slurm.ESLURM_INVALID_LICENSES) |
| licenses = "matlab:2,ansys" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
