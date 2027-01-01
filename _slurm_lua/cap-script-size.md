---
layout: script
title: "Cap the size of batch scripts"
seo_title: "Cap the size of batch scripts - Slurm job_submit.lua"
description: "Reject very large batch scripts, which usually have data pasted into them. The script is stored in controller memory and in the state save for as long as..."
summary: "Reject very large batch scripts, which usually have data pasted into them. The script is stored in controller memory and in the state save for as long as the job exists."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-script-size.lua"
download: /assets/slurm-lua/cap-script-size.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap the size of batch scripts", "slurm batch script checks", "cap script size"]
related:
  - { slug: reject-binary-script, title: "Reject binaries submitted as batch scripts" }
  - { slug: warn-malformed-sbatch-lines, title: "Warn about mistyped #SBATCH directive lines" }
  - { slug: reject-pbs-only-scripts, title: "Reject scripts that only have #PBS directives" }
  - { slug: inject-script-preamble, title: "Insert a site preamble into every batch script" }
  - { slug: cli-block-scripts-from-tmp, title: "Refuse batch scripts stored in /tmp" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-script-size.lua](/assets/slurm-lua/cap-script-size.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-script-size.lua
  Cap the size of batch scripts

  Reject very large batch scripts, which usually have data pasted into them.
  The script is stored in controller memory and in the state save for as
  long as the job exists.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-script-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_BYTES = 256 * 1024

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
  if is_batch(job_desc) and #job_desc.script > MAX_BYTES then
    return reject("Batch script is %d KB; the limit is %d KB. Keep data in files, not in the script.",
                  math.floor(#job_desc.script / 1024), math.floor(MAX_BYTES / 1024))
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
| `MAX_BYTES` | `256 * 1024` |  |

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
| script = "#!/bin/bash\nxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx…" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\nhostname\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
