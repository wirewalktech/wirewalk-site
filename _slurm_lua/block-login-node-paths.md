---
layout: script
title: "Reject scripts that use login-node-only paths"
seo_title: "Reject scripts that use login-node-only paths (job_submit.lua)"
description: "Reject scripts that refer to paths existing only on login nodes, such as a local software tree, and name the equivalent path that compute nodes can see."
summary: "Reject scripts that refer to paths existing only on login nodes, such as a local software tree, and name the equivalent path that compute nodes can see."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-login-node-paths.lua"
download: /assets/slurm-lua/block-login-node-paths.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject scripts that use login-node-only paths", "slurm batch script checks", "block login node paths"]
related:
  - { slug: require-shebang, title: "Require a shebang line in batch scripts" }
  - { slug: reject-crlf-scripts, title: "Reject batch scripts with Windows line endings" }
  - { slug: reject-empty-script, title: "Reject batch scripts with no commands" }
  - { slug: warn-late-sbatch-directives, title: "Warn about #SBATCH lines after the first command" }
  - { slug: require-time-for-large-jobs, title: "Require a time limit only on multi-node jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-login-node-paths.lua](/assets/slurm-lua/block-login-node-paths.lua){: .download-link} 60 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-login-node-paths.lua
  Reject scripts that use login-node-only paths

  Reject scripts that refer to paths existing only on login nodes, such as a
  local software tree, and name the equivalent path that compute nodes can
  see.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-login-node-paths/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOGIN_ONLY = { ["/opt/login-tools/"] = "/apps/", ["/local/home/"] = "/home/" } -- login-only prefix -> replacement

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
      for prefix, instead in pairs(LOGIN_ONLY) do
        if line:find(prefix, 1, true) then
          return reject("%s exists only on the login nodes. Use %s in batch jobs.", prefix, instead)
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
| `LOGIN_ONLY` | `{ ["/opt/login-tools/"] = "/apps/", ["/local/home/"] = "/ho…` | login-only prefix -> replacement |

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
| script = "#!/bin/bash\n/opt/login-tools/bin/convert x\n" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\n/apps/bin/convert x\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
