---
layout: script
title: "Allow only selected dependency types"
seo_title: "Allow only selected dependency types - Slurm job_submit.lua"
description: "Accept only the dependency keywords the site supports and reject the rest by name, for example to keep aftercorr or singleton out of a cluster where they..."
summary: "Accept only the dependency keywords the site supports and reject the rest by name, for example to keep aftercorr or singleton out of a cluster where they caused scheduling trouble."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: arrays-deps
category_title: "Job arrays and dependencies"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-dependency-types.lua"
download: /assets/slurm-lua/restrict-dependency-types.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua allow only selected dependency types", "slurm job arrays and dependencies", "restrict dependency types"]
related:
  - { slug: reject-dependency-on-missing-job, title: "Reject dependencies on jobs that do not exist" }
  - { slug: dependency-same-user-only, title: "Allow dependencies only on your own jobs" }
  - { slug: reject-unparseable-array-spec, title: "Reject malformed --array specifications" }
  - { slug: warn-single-task-array, title: "Point out arrays with a single task" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-dependency-types.lua](/assets/slurm-lua/restrict-dependency-types.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-dependency-types.lua
  Allow only selected dependency types

  Accept only the dependency keywords the site supports and reject the rest
  by name, for example to keep aftercorr or singleton out of a cluster where
  they caused scheduling trouble.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-dependency-types/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED = { afterok = true, afterany = true, afternotok = true, after = true }
local ALLOWED_NAMES = "after, afterany, afternotok, afterok"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dep = job_desc.dependency
  if dep == nil then return slurm.SUCCESS end
  for term in dep:gmatch("[^,?]+") do
    local kind = term:match("^(%a+)")
    if kind and not ALLOWED[kind] then
      return reject("Dependency type '%s' is not enabled here. Allowed: %s.", kind, ALLOWED_NAMES)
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
| `ALLOWED` | `{ afterok = true, afterany = true, afternotok = true, after…` |  |
| `ALLOWED_NAMES` | `"after, afterany, afternotok, afterok"` |  |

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
| dependency = "singleton" | rejected (slurm.ERROR) |
| dependency = "afterok:1,aftercorr:2" | rejected (slurm.ERROR) |
| dependency = "afterok:1?afterany:2" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
