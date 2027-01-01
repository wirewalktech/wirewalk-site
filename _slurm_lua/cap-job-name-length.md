---
layout: script
title: "Cap the length of job names"
seo_title: "Cap the length of job names - Slurm job_submit.lua"
description: "Reject job names longer than a limit. Very long names break column layouts in monitoring tools and are sometimes used to smuggle data into accounting."
summary: "Reject job names longer than a limit. Very long names break column layouts in monitoring tools and are sometimes used to smuggle data into accounting."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-job-name-length.lua"
download: /assets/slurm-lua/cap-job-name-length.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap the length of job names", "slurm job names, comments and mail", "cap job name length"]
related:
  - { slug: sanitize-job-name, title: "Replace awkward characters in job names" }
  - { slug: prefix-job-name-with-account, title: "Prefix job names with the account" }
  - { slug: strip-mail-for-large-arrays, title: "Turn off email for large job arrays" }
  - { slug: restrict-mail-domains, title: "Allow job email only to approved domains" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-job-name-length.lua](/assets/slurm-lua/cap-job-name-length.lua){: .download-link} 43 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-job-name-length.lua
  Cap the length of job names

  Reject job names longer than a limit. Very long names break column layouts
  in monitoring tools and are sometimes used to smuggle data into
  accounting.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-job-name-length/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_LENGTH = 64

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.name ~= nil and #job_desc.name > MAX_LENGTH then
    return reject("Job name is %d characters; the limit is %d.", #job_desc.name, MAX_LENGTH)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAX_LENGTH` | `64` |  |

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
| name = "nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnn…" | rejected (slurm.ERROR) |
| name = "ok" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
