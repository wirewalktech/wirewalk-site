---
layout: script
title: "Cap the length of job comments"
seo_title: "Cap the length of job comments - Slurm job_submit.lua"
description: "Truncate over-long --comment values. The field is stored in the accounting database when AccountingStoreFlags includes job_comment, and multi-kilobyte..."
summary: "Truncate over-long --comment values. The field is stored in the accounting database when AccountingStoreFlags includes job_comment, and multi-kilobyte comments bloat it."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "cap-comment-length.lua"
download: /assets/slurm-lua/cap-comment-length.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua cap the length of job comments", "slurm job names, comments and mail", "cap comment length"]
related:
  - { slug: require-ticket-in-comment, title: "Require a ticket number for restricted partitions" }
  - { slug: block-mail-to-other-users, title: "Allow job email only to the submitting user" }
  - { slug: strip-time-percent-mails, title: "Remove time-limit percentage notifications" }
  - { slug: require-job-name, title: "Require a meaningful job name" }
  - { slug: cap-output-path-length, title: "Cap the length of output file paths" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download cap-comment-length.lua](/assets/slurm-lua/cap-comment-length.lua){: .download-link} 36 lines, Lua 5.1 to 5.4.

```lua
--[[
  cap-comment-length.lua
  Cap the length of job comments

  Truncate over-long --comment values. The field is stored in the accounting
  database when AccountingStoreFlags includes job_comment, and
  multi-kilobyte comments bloat it.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-comment-length/
  Wirewalk Advisory. Provided as is, without warranty.
]]


-- Settings. Edit these for your site.
local MAX_LENGTH = 200

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.comment ~= nil and #job_desc.comment > MAX_LENGTH then
    job_desc.comment = job_desc.comment:sub(1, MAX_LENGTH)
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
| `MAX_LENGTH` | `200` |  |

## Install

1. Copy the script to the directory that holds `slurm.conf` on the controller (and backup controller) and name it `job_submit.lua`.
2. Set `JobSubmitPlugins=lua` in `slurm.conf`.
3. Restart slurmctld the first time you enable the plugin. After that, slurmctld notices edits to the file on its own.
4. Submit a test job from a non-privileged account and watch `slurmctld.log`.

Slurm loads one `job_submit.lua`. To run this rule together with others, keep each in its own file and use the [rule chain loader](/slurm-lua/job-submit-chain/).

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| comment = "ccccccccccccccccccccccccccccccccccccccccccccccc…" | accepted; comment = "ccccccccccccccccccccccccccccccccccccccccccccccc…" |
| comment = "short" | accepted; comment = "short" |
| a request with nothing set | accepted |

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
