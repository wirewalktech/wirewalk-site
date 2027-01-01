---
layout: script
title: "Count submissions per user and log totals"
seo_title: "Count submissions per user and log totals (job_submit.lua)"
description: "Keep an in-memory count of submissions per user and write the totals to the log every so many submissions. A cheap view of who drives scheduler load."
summary: "Keep an in-memory count of submissions per user and write the totals to the log every so many submissions. A cheap view of who drives scheduler load."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "submission-counters.lua"
download: /assets/slurm-lua/submission-counters.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua count submissions per user and log totals", "slurm logging and audit", "submission counters"]
related:
  - { slug: debug-dump-job-desc, title: "Dump the job request to the log for debugging" }
  - { slug: stamp-policy-version, title: "Stamp the policy version on every job" }
  - { slug: log-interactive-sessions, title: "Log interactive session requests" }
  - { slug: log-every-submission, title: "Log one line per job submission" }
  - { slug: rate-limit-submissions, title: "Rate-limit job submissions per user" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download submission-counters.lua](/assets/slurm-lua/submission-counters.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  submission-counters.lua
  Count submissions per user and log totals

  Keep an in-memory count of submissions per user and write the totals to
  the log every so many submissions. A cheap view of who drives scheduler
  load.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/submission-counters/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local REPORT_EVERY = 1000
local TOP = 5

local counts, total = {}, 0

local function check(job_desc, part_list, uid, job_rec)
  local user = job_desc.user_name or tostring(uid)
  counts[user] = (counts[user] or 0) + 1
  total = total + 1
  if total % REPORT_EVERY == 0 then
    local rows = {}
    for name, n in pairs(counts) do rows[#rows + 1] = { name = name, n = n } end
    table.sort(rows, function(x, y) return x.n > y.n end)
    local top = {}
    for i = 1, math.min(TOP, #rows) do top[#top + 1] = rows[i].name .. "=" .. rows[i].n end
    slurm.log_info("job_submit: %d submissions since load; top: %s", total, table.concat(top, " "))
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
| `REPORT_EVERY` | `1000` |  |
| `TOP` | `5` |  |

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
| user_name = "alice"; repeated 1000 times | accepted; message contains "1000 submissions since load; top: alice=1000" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
