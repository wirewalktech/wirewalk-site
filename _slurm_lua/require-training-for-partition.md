---
layout: script
title: "Require training before using a partition"
seo_title: "Require training before using a partition (job_submit.lua)"
description: "Let only users listed in a file submit to selected partitions, for example after they have completed GPU onboarding. Everyone else gets a link to the course."
summary: "Let only users listed in a file submit to selected partitions, for example after they have completed GPU onboarding. Everyone else gets a link to the course."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-training-for-partition.lua"
download: /assets/slurm-lua/require-training-for-partition.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require training before using a partition", "slurm user and group access", "require training for partition"]
related:
  - { slug: block-users-over-quota, title: "Reject jobs from users over their storage quota" }
  - { slug: restrict-partition-to-gids, title: "Restrict partitions by primary group id" }
  - { slug: confine-guest-accounts, title: "Confine guest users to one partition" }
  - { slug: cap-cpus-for-listed-users, title: "Apply per-user CPU caps from a table" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-training-for-partition.lua](/assets/slurm-lua/require-training-for-partition.lua){: .download-link} 75 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-training-for-partition.lua
  Require training before using a partition

  Let only users listed in a file submit to selected partitions, for example
  after they have completed GPU onboarding. Everyone else gets a link to the
  course.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-training-for-partition/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GATED = { gpu = true }
local TRAINED_FILE = "/etc/slurm/gpu_trained_users"
local COURSE_URL = "https://hpc.example.org/gpu-onboarding"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Partitions named in the request as a list. Empty when the user named none.
local function partitions_of(job_desc)
  local out = {}
  if job_desc.partition == nil then return out end
  for name in string.gmatch(job_desc.partition, "[^,]+") do
    out[#out + 1] = name
  end
  return out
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
  local trained
  for _, name in ipairs(partitions_of(job_desc)) do
    if GATED[name] then
      trained = trained or read_list(TRAINED_FILE) or {}
      if not trained[job_desc.user_name or ""] then
        return reject("Partition %s needs a short onboarding first: %s", name, COURSE_URL)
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
| `GATED` | `{ gpu = true }` |  |
| `TRAINED_FILE` | `"/etc/slurm/gpu_trained_users"` |  |
| `COURSE_URL` | `"https://hpc.example.org/gpu-onboarding"` |  |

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
| partition = "gpu"; user_name = "alice"; /etc/slurm/gpu_trained_users contains "alice" | accepted |
| partition = "gpu"; user_name = "bob"; /etc/slurm/gpu_trained_users contains "alice" | rejected (slurm.ERROR) |
| partition = "batch"; user_name = "bob" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
