---
layout: script
title: "Warn about mistyped #SBATCH directive lines"
seo_title: "Warn about mistyped #SBATCH directive lines (job_submit.lua)"
description: "Spot lines that were clearly meant as directives but will be treated as comments, such as '# SBATCH', '#sbatch' or '#SBATCH--time', and tell the user..."
summary: "Spot lines that were clearly meant as directives but will be treated as comments, such as '# SBATCH', '#sbatch' or '#SBATCH--time', and tell the user which line to fix."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-malformed-sbatch-lines.lua"
download: /assets/slurm-lua/warn-malformed-sbatch-lines.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn about mistyped #sbatch directive lines", "slurm batch script checks", "warn malformed sbatch lines"]
related:
  - { slug: reject-pbs-only-scripts, title: "Reject scripts that only have #PBS directives" }
  - { slug: inject-script-preamble, title: "Insert a site preamble into every batch script" }
  - { slug: block-secrets-in-script, title: "Reject batch scripts that contain credentials" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-malformed-sbatch-lines.lua](/assets/slurm-lua/warn-malformed-sbatch-lines.lua){: .download-link} 54 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-malformed-sbatch-lines.lua
  Warn about mistyped #SBATCH directive lines

  Spot lines that were clearly meant as directives but will be treated as
  comments, such as '# SBATCH', '#sbatch' or '#SBATCH--time', and tell the
  user which line to fix.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-malformed-sbatch-lines/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
    local bad = line:match("^#%s+SBATCH%s") or line:match("^#[Ss]batch%s") or line:match("^#sBATCH") or
                line:match("^#SBATCH%-") or line:match("^##SBATCH%s+%-")
    if bad then
      note("This line is not read as a directive: '%s'. It must start with exactly '#SBATCH ' followed by the option.", line)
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
| script = "#!/bin/bash\n# SBATCH --time=10\n" | accepted; message contains "not read as a directive" |
| script = "#!/bin/bash\n#SBATCH--mem=4G\n" | accepted; message contains "not read as a directive" |
| script = "#!/bin/bash\n#SBATCH --time=10\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Lines starting with ##SBATCH are a common way to comment a directive out on purpose; they trigger the hint too.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
