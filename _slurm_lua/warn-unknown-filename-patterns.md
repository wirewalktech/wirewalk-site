---
layout: script
title: "Warn about unknown % patterns in output names"
seo_title: "Warn about unknown % patterns in output names (job_submit.lua)"
description: "Flag percent codes in --output and --error that Slurm does not define. They are left in the file name as typed, which is rarely what the user wanted."
summary: "Flag percent codes in --output and --error that Slurm does not define. They are left in the file name as typed, which is rarely what the user wanted."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: io-paths
category_title: "Output paths and working directories"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "warn-unknown-filename-patterns.lua"
download: /assets/slurm-lua/warn-unknown-filename-patterns.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua warn about unknown % patterns in output names", "slurm output paths and working directories", "warn unknown filename patterns"]
related:
  - { slug: warn-output-on-node-local-disk, title: "Warn when job output goes to node-local disk" }
  - { slug: block-output-under-system-dirs, title: "Block job I/O paths under system directories" }
  - { slug: require-stderr-separate-for-arrays, title: "Keep array stderr in per-task files" }
  - { slug: block-output-prefixes, title: "Block job output on forbidden filesystems" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download warn-unknown-filename-patterns.lua](/assets/slurm-lua/warn-unknown-filename-patterns.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
--[[
  warn-unknown-filename-patterns.lua
  Warn about unknown % patterns in output names

  Flag percent codes in --output and --error that Slurm does not define.
  They are left in the file name as typed, which is rarely what the user
  wanted.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-unknown-filename-patterns/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KNOWN = "AaJjNnstux%" -- pattern letters defined by sbatch

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "" }) do
    for code in path:gmatch("%%%d*(.)") do
      if not KNOWN:find(code, 1, true) then
        note("'%%%s' in %s is not a Slurm filename pattern. Valid ones include %%j, %%x, %%u, %%N, %%A and %%a.", code, path)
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
| `KNOWN` | `"AaJjNnstux%"` | pattern letters defined by sbatch |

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
| std_out = "out-%d-%j.log" | accepted; message contains "not a Slurm filename pattern" |
| std_out = "out-%4a-%A.log" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
