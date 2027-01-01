---
layout: script
title: "Validate --dependency strings at submit time"
seo_title: "Validate --dependency strings at submit time (job_submit.lua)"
description: "Check the dependency expression for unknown keywords and malformed job ids and reject it with an example."
summary: "Check the dependency expression for unknown keywords and malformed job ids and reject it with an example. Catches afterok=123 and similar mistakes with a readable message."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "validate-dependency-syntax.lua"
download: /assets/slurm-lua/validate-dependency-syntax.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua validate --dependency strings at submit time", "slurm job arrays and dependencies", "validate dependency syntax"]
related:
  - { slug: cap-dependency-count, title: "Limit how many jobs one job may depend on" }
  - { slug: kill-jobs-with-invalid-dependency, title: "Cancel jobs whose dependency can never be met" }
  - { slug: restrict-dependency-types, title: "Allow only selected dependency types" }
  - { slug: reject-dependency-on-missing-job, title: "Reject dependencies on jobs that do not exist" }
  - { slug: bb-validate-directives, title: "Validate #BB_LUA directives at submit time" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download validate-dependency-syntax.lua](/assets/slurm-lua/validate-dependency-syntax.lua){: .download-link} 57 lines, Lua 5.1 to 5.4.

```lua
--[[
  validate-dependency-syntax.lua
  Validate --dependency strings at submit time

  Check the dependency expression for unknown keywords and malformed job ids
  and reject it with an example. Catches afterok=123 and similar mistakes
  with a readable message.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/validate-dependency-syntax/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KINDS = { after = true, afterany = true, afterburstbuffer = true, aftercorr = true,
          afternotok = true, afterok = true, singleton = true }

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for term in dep:gmatch("[^,?]+") do
    local kind, rest = term:match("^(%a+):?(.*)$")
    if kind == nil or not KINDS[kind] then
      return reject_with(slurm.ESLURM_DEPENDENCY, "Cannot read dependency '%s'. Example: --dependency=afterok:12345", term)
    end
    if kind ~= "singleton" then
      if rest == "" then return reject_with(slurm.ESLURM_DEPENDENCY, "Dependency '%s' needs a job id.", term) end
      for id in rest:gmatch("[^:]+") do
        if not id:match("^%d+[_%d%+]*$") then
          return reject_with(slurm.ESLURM_DEPENDENCY, "'%s' in dependency '%s' is not a job id.", id, term)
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
| `KINDS` | `{ after = true, afterany = true, afterburstbuffer = true, a…` |  |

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
| dependency = "afterok=123" | rejected (slurm.ESLURM_DEPENDENCY) |
| dependency = "afterok:abc" | rejected (slurm.ESLURM_DEPENDENCY) |
| dependency = "afterok:" | rejected (slurm.ESLURM_DEPENDENCY) |
| dependency = "afterok:123:124,afterany:99_4" | accepted |
| dependency = "singleton" | accepted |
| dependency = "after:123+5" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 7 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
