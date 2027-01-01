---
layout: script
title: "Insert a site preamble into every batch script"
seo_title: "Insert a site preamble into every batch script"
description: "Add a line right after the shebang that sources a site profile, so every batch job starts with the same module setup and environment regardless of the..."
summary: "Add a line right after the shebang that sources a site profile, so every batch job starts with the same module setup and environment regardless of the user's dotfiles."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "inject-script-preamble.lua"
download: /assets/slurm-lua/inject-script-preamble.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua insert a site preamble into every batch script", "slurm batch script checks", "inject script preamble"]
related:
  - { slug: block-secrets-in-script, title: "Reject batch scripts that contain credentials" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
  - { slug: warn-no-launcher-in-multinode-script, title: "Warn when a multi-node script never calls srun" }
  - { slug: block-placeholder-jobs, title: "Reject jobs that only sleep to hold resources" }
  - { slug: inject-site-environment, title: "Add site variables to every batch job" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download inject-script-preamble.lua](/assets/slurm-lua/inject-script-preamble.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  inject-script-preamble.lua
  Insert a site preamble into every batch script

  Add a line right after the shebang that sources a site profile, so every
  batch job starts with the same module setup and environment regardless of
  the user's dotfiles.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/inject-script-preamble/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PREAMBLE = ". /etc/profile.d/site-hpc.sh" -- one shell line added after the shebang

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local script = job_desc.script
  if script:find(PREAMBLE, 1, true) then return slurm.SUCCESS end
  local first, rest = script:match("^(#![^\n]*\n)(.*)$")
  if first and (first:find("bash", 1, true) or first:match("/sh%s*$") or first:match("/sh\n")) then
    job_desc.script = first .. PREAMBLE .. "\n" .. rest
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
| `PREAMBLE` | `". /etc/profile.d/site-hpc.sh"` | one shell line added after the shebang |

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
| script = "#!/bin/bash\n#SBATCH -t 5\nhostname\n" | accepted; script = "#!/bin/bash\n. /etc/profile.d/site-hpc.sh\n#SBA…" |
| script = "#!/usr/bin/env python3\nprint(1)\n" | accepted; script = "#!/usr/bin/env python3\nprint(1)\n" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Changing user scripts surprises people. Announce it, and keep the preamble to one harmless line.
- Directives are parsed by sbatch before the plugin runs, so inserting a line above them does no harm.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
