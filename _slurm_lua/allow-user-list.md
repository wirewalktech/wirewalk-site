---
layout: script
title: "Accept submissions only from an allow list"
seo_title: "Accept submissions only from an allow list (job_submit.lua)"
description: "Accept jobs only from users named in a local file, for early-access periods and acceptance testing."
summary: "Accept jobs only from users named in a local file, for early-access periods and acceptance testing. A missing file fails open and logs an error so a typo does not lock everyone out."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "allow-user-list.lua"
download: /assets/slurm-lua/allow-user-list.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua accept submissions only from an allow list", "slurm user and group access", "allow user list"]
related:
  - { slug: restrict-submit-hosts, title: "Accept jobs only from approved submit hosts" }
  - { slug: block-root-jobs, title: "Block jobs submitted as root" }
  - { slug: block-system-uids, title: "Block jobs from system accounts" }
  - { slug: rate-limit-submissions, title: "Rate-limit job submissions per user" }
  - { slug: restrict-dependency-types, title: "Allow only selected dependency types" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download allow-user-list.lua](/assets/slurm-lua/allow-user-list.lua){: .download-link} 63 lines, Lua 5.1 to 5.4.

```lua
--[[
  allow-user-list.lua
  Accept submissions only from an allow list

  Accept jobs only from users named in a local file, for early-access
  periods and acceptance testing. A missing file fails open and logs an
  error so a typo does not lock everyone out.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/allow-user-list/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOW_FILE = "/etc/slurm/allow_users"

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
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

local function check(job_desc, part_list, uid, job_rec)
  if uid == 0 then return slurm.SUCCESS end
  local allowed = read_list(ALLOW_FILE)
  if allowed == nil then
    slurm.log_error("job_submit: %s is missing; allowing all submissions", ALLOW_FILE)
    return slurm.SUCCESS
  end
  if not allowed[job_desc.user_name or ""] then
    return reject_with(slurm.ESLURM_ACCESS_DENIED, "The cluster is open to early-access users only for now.")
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
| `ALLOW_FILE` | `"/etc/slurm/allow_users"` |  |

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
| user_name = "alice"; /etc/slurm/allow_users contains "alice" | accepted |
| user_name = "bob"; /etc/slurm/allow_users contains "alice" | rejected (slurm.ESLURM_ACCESS_DENIED) |
| user_name = "bob" | accepted |
| user_name = "root"; submitted by root; /etc/slurm/allow_users contains "alice" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
