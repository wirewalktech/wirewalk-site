---
layout: script
title: "Rate-limit job submissions per user"
seo_title: "Rate-limit job submissions per user - Slurm job_submit.lua"
description: "Limit each user to a number of submissions per time window, counted in the plugin's memory. Slows down runaway submit loops before they bury the controller."
summary: "Limit each user to a number of submissions per time window, counted in the plugin's memory. Slows down runaway submit loops before they bury the controller."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "rate-limit-submissions.lua"
download: /assets/slurm-lua/rate-limit-submissions.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua rate-limit job submissions per user", "slurm user and group access", "rate limit submissions"]
related:
  - { slug: cap-queued-jobs-per-user, title: "Cap pending and running jobs per user" }
  - { slug: require-training-for-partition, title: "Require training before using a partition" }
  - { slug: block-users-over-quota, title: "Reject jobs from users over their storage quota" }
  - { slug: restrict-partition-to-gids, title: "Restrict partitions by primary group id" }
  - { slug: submission-counters, title: "Count submissions per user and log totals" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download rate-limit-submissions.lua](/assets/slurm-lua/rate-limit-submissions.lua){: .download-link} 55 lines, Lua 5.1 to 5.4.

```lua
--[[
  rate-limit-submissions.lua
  Rate-limit job submissions per user

  Limit each user to a number of submissions per time window, counted in the
  plugin's memory. Slows down runaway submit loops before they bury the
  controller.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/rate-limit-submissions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_SUBMITS = 60 -- submissions allowed per window, per user
local WINDOW_SECONDS = 60

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local seen = {} -- uid -> { start, count }; lives as long as the script stays loaded

local function check(job_desc, part_list, uid, job_rec)
  local now = os.time()
  local id = job_desc.user_id
  local entry = seen[id]
  if entry == nil or now - entry.start >= WINDOW_SECONDS then
    entry = { start = now, count = 0 }
    seen[id] = entry
  end
  entry.count = entry.count + 1
  if id ~= 0 and entry.count > MAX_SUBMITS then
    return reject_with(slurm.ESLURM_SUBMISSIONS_DISABLED,
                       "Too many submissions: more than %d in %d seconds. Use a job array, or wait a moment.", MAX_SUBMITS, WINDOW_SECONDS)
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
| `MAX_SUBMITS` | `60` | submissions allowed per window, per user |
| `WINDOW_SECONDS` | `60` |  |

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
| a request with nothing set | accepted |
| a request with nothing set; repeated 61 times | rejected (slurm.ESLURM_SUBMISSIONS_DISABLED) |
| a request with nothing set; repeated 60 times | accepted |
| a request with nothing set; repeated 100 times, 2 s apart | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Counters reset when slurmctld restarts or the script is reloaded.
- Each task of an array counts once, so arrays are the way around the limit, which is the point.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
