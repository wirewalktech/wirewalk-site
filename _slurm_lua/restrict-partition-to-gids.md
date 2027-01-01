---
layout: script
title: "Restrict partitions by primary group id"
seo_title: "Restrict partitions by primary group id - Slurm job_submit.lua"
description: "Allow submissions to selected partitions only from users whose primary group is listed. Works without AllowGroups, which needs group membership resolved..."
summary: "Allow submissions to selected partitions only from users whose primary group is listed. Works without AllowGroups, which needs group membership resolved on the controller."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-partition-to-gids.lua"
download: /assets/slurm-lua/restrict-partition-to-gids.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua restrict partitions by primary group id", "slurm user and group access", "restrict partition to gids"]
related:
  - { slug: confine-guest-accounts, title: "Confine guest users to one partition" }
  - { slug: cap-cpus-for-listed-users, title: "Apply per-user CPU caps from a table" }
  - { slug: block-job-submission-from-jobs, title: "Block sbatch from inside running jobs" }
  - { slug: deny-user-list, title: "Reject submissions from users in a deny file" }
  - { slug: default-account-by-gid, title: "Set the account from the primary group id" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-partition-to-gids.lua](/assets/slurm-lua/restrict-partition-to-gids.lua){: .download-link} 56 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-partition-to-gids.lua
  Restrict partitions by primary group id

  Allow submissions to selected partitions only from users whose primary
  group is listed. Works without AllowGroups, which needs group membership
  resolved on the controller.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-partition-to-gids/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local GIDS = { bigmem = { [2001] = true, [2002] = true } } -- partition -> allowed primary gids

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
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

local function check(job_desc, part_list, uid, job_rec)
  for _, name in ipairs(partitions_of(job_desc)) do
    local allowed = GIDS[name]
    if allowed and not allowed[job_desc.group_id] and uid ~= 0 then
      return reject_with(slurm.ESLURM_ACCESS_DENIED, "Partition %s is restricted to its owner group.", name)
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
| `GIDS` | `{ bigmem = { [2001] = true, [2002] = true } }` | partition -> allowed primary gids |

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
| partition = "bigmem"; group_id = 1000 | rejected (slurm.ESLURM_ACCESS_DENIED) |
| partition = "bigmem"; group_id = 2001 | accepted |
| partition = "batch"; group_id = 1000 | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Only the primary group sent with the job is checked, not supplementary groups.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
