---
layout: script
title: "Prefix job names with the account"
seo_title: "Prefix job names with the account - Slurm job_submit.lua"
description: "Prepend the charge account to each job name unless it is already there, so a plain squeue listing shows at a glance whose project each job belongs to."
summary: "Prepend the charge account to each job name unless it is already there, so a plain squeue listing shows at a glance whose project each job belongs to."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "prefix-job-name-with-account.lua"
download: /assets/slurm-lua/prefix-job-name-with-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua prefix job names with the account", "slurm job names, comments and mail", "prefix job name with account"]
related:
  - { slug: strip-mail-for-large-arrays, title: "Turn off email for large job arrays" }
  - { slug: restrict-mail-domains, title: "Allow job email only to approved domains" }
  - { slug: default-mail-domain, title: "Complete bare user names in --mail-user" }
  - { slug: default-mail-on-failure, title: "Send mail on failure when an address is given" }
  - { slug: validate-account-format, title: "Validate the format of account names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download prefix-job-name-with-account.lua](/assets/slurm-lua/prefix-job-name-with-account.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
--[[
  prefix-job-name-with-account.lua
  Prefix job names with the account

  Prepend the charge account to each job name unless it is already there, so
  a plain squeue listing shows at a glance whose project each job belongs
  to.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prefix-job-name-with-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SEPARATOR = ":"

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account
  local name = job_desc.name
  if account == nil or name == nil then return slurm.SUCCESS end
  if name:sub(1, #account + 1) ~= account .. SEPARATOR then
    job_desc.name = account .. SEPARATOR .. name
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
| `SEPARATOR` | `":"` |  |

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
| name = "relax"; account = "physics" | accepted; name = "physics:relax" |
| name = "physics:relax"; account = "physics" | accepted; name = "physics:relax" |
| account = "physics" | accepted; name left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
