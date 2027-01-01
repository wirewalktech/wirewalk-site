---
layout: script
title: "Block batch scripts containing banned patterns"
seo_title: "Block batch scripts containing banned patterns"
description: "Reject scripts that match any entry in a list of Lua patterns, each with its own explanation."
summary: "Reject scripts that match any entry in a list of Lua patterns, each with its own explanation. A general tool for site rules such as no ssh to compute nodes or no nohup."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-patterns-in-script.lua"
download: /assets/slurm-lua/block-patterns-in-script.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua block batch scripts containing banned patterns", "slurm batch script checks", "block patterns in script"]
related:
  - { slug: warn-mpirun-use-srun, title: "Suggest srun when a script calls mpirun" }
  - { slug: cap-script-size, title: "Cap the size of batch scripts" }
  - { slug: reject-binary-script, title: "Reject binaries submitted as batch scripts" }
  - { slug: warn-malformed-sbatch-lines, title: "Warn about mistyped #SBATCH directive lines" }
  - { slug: cli-block-scripts-from-tmp, title: "Refuse batch scripts stored in /tmp" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-patterns-in-script.lua](/assets/slurm-lua/block-patterns-in-script.lua){: .download-link} 64 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-patterns-in-script.lua
  Block batch scripts containing banned patterns

  Reject scripts that match any entry in a list of Lua patterns, each with
  its own explanation. A general tool for site rules such as no ssh to
  compute nodes or no nohup.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-patterns-in-script/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BANNED = {
  { pattern = "%f[%w]nohup%f[%W]", why = "nohup; the job is already detached" },
  { pattern = "%f[%w]sudo%f[%W]",  why = "sudo is not available on compute nodes" },
  { pattern = "%f[%w]ssh%s+node",  why = "ssh to compute nodes; use srun" },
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

-- Iterate over the lines of the batch script.
local function script_lines(job_desc)
  return string.gmatch(job_desc.script or "", "[^\r\n]+")
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    if not line:match("^%s*#") then
      for _, rule in ipairs(BANNED) do
        if line:match(rule.pattern) then
          return reject("Not allowed in batch scripts: %s (line: %s)", rule.why, line)
        end
      end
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
| `BANNED` | `table, see script` |  |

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
| script = "#!/bin/bash\nnohup ./run &\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\nssh node12 hostname\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\n# nohup is bad\n./run\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
