---
layout: script
title: "Submit jobs from listed users in held state"
seo_title: "Submit jobs from listed users in held state (job_submit.lua)"
description: "Hold every job from users named in a file, for example new accounts waiting for training or users under investigation."
summary: "Hold every job from users named in a file, for example new accounts waiting for training or users under investigation. Edit the file; no reconfigure is needed."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "hold-jobs-for-listed-users.lua"
download: /assets/slurm-lua/hold-jobs-for-listed-users.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua submit jobs from listed users in held state", "slurm priority, nice and holds", "hold jobs for listed users"]
related:
  - { slug: cap-user-nice, title: "Cap how much nice a user can add" }
  - { slug: deprioritize-gpu-hoarding, title: "Add nice to jobs asking for many GPUs" }
  - { slug: nice-large-arrays, title: "Add a nice value to large job arrays" }
  - { slug: nice-by-job-size, title: "Scale nice value with job size" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download hold-jobs-for-listed-users.lua](/assets/slurm-lua/hold-jobs-for-listed-users.lua){: .download-link} 63 lines, Lua 5.1 to 5.4.

```lua
--[[
  hold-jobs-for-listed-users.lua
  Submit jobs from listed users in held state

  Hold every job from users named in a file, for example new accounts
  waiting for training or users under investigation. Edit the file; no
  reconfigure is needed.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/hold-jobs-for-listed-users/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local HOLD_FILE = "/etc/slurm/held_users" -- one user name per line

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- Read a one-entry-per-line file into a set. Blank lines and # comments are
-- skipped. Returns nil when the file cannot be opened.
local function read_list(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local set = {}
  for line in fh:lines() do
    local item = line:match("^%s*([^#%s]+)")
    if item then set[item] = true end
  end
  fh:close()
  return set
end

-- Submit the job held (priority 0) so an administrator has to release it.
local function hold(job_desc)
  job_desc.priority = 0
end

local function check(job_desc, part_list, uid, job_rec)
  local held = read_list(HOLD_FILE)
  if held and held[job_desc.user_name or ""] then
    hold(job_desc)
    note("Your jobs are currently held by the HPC team. Please contact support.")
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
| `HOLD_FILE` | `"/etc/slurm/held_users"` | one user name per line |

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
| user_name = "bob"; /etc/slurm/held_users contains "# held\nbob\ncarol" | accepted; priority = 0 |
| user_name = "alice"; /etc/slurm/held_users contains "bob" | accepted; priority left unset |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The file is read on every submission. Keep it small and on local disk, never on a network filesystem.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
