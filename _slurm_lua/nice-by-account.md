---
layout: script
title: "Apply a nice value by charge account"
seo_title: "Apply a nice value by charge account - Slurm job_submit.lua"
description: "Add a fixed nice value to jobs from listed accounts, for example accounts that have used up their allocation but are still allowed to run at the back of..."
summary: "Add a fixed nice value to jobs from listed accounts, for example accounts that have used up their allocation but are still allowed to run at the back of the queue."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: priority
category_title: "Priority, nice and holds"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "nice-by-account.lua"
download: /assets/slurm-lua/nice-by-account.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua apply a nice value by charge account", "slurm priority, nice and holds", "nice by account"]
related:
  - { slug: site-factor-by-account, title: "Set the site priority factor by account" }
  - { slug: site-factor-short-jobs, title: "Boost short jobs with the site priority factor" }
  - { slug: hold-large-jobs-for-review, title: "Hold very large jobs for administrator review" }
  - { slug: block-user-priority-option, title: "Ignore user-supplied --priority values" }
  - { slug: cap-time-by-account, title: "Cap time limits by charge account" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download nice-by-account.lua](/assets/slurm-lua/nice-by-account.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
--[[
  nice-by-account.lua
  Apply a nice value by charge account

  Add a fixed nice value to jobs from listed accounts, for example accounts
  that have used up their allocation but are still allowed to run at the
  back of the queue.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/nice-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NICE = { overdrawn = 5000, trial = 200 } -- account -> nice

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account or ""
  local nice = NICE[account]
  if nice and job_desc.nice == slurm.NO_VAL then
    job_desc.nice = slurm.NICE_OFFSET + nice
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
| `NICE` | `{ overdrawn = 5000, trial = 200 }` | account -> nice |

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
| account = "trial" | accepted; nice = 2147483848 |
| account = "physics" | accepted; nice left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
