---
layout: script
title: "Require a ticket number for restricted partitions"
seo_title: "Require a ticket number for restricted partitions"
description: "Accept jobs in selected partitions only when the comment carries a ticket reference, tying each use of scarce hardware to an approved request."
summary: "Accept jobs in selected partitions only when the comment carries a ticket reference, tying each use of scarce hardware to an approved request."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "require-ticket-in-comment.lua"
download: /assets/slurm-lua/require-ticket-in-comment.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua require a ticket number for restricted partitions", "slurm job names, comments and mail", "require ticket in comment"]
related:
  - { slug: block-mail-to-other-users, title: "Allow job email only to the submitting user" }
  - { slug: strip-time-percent-mails, title: "Remove time-limit percentage notifications" }
  - { slug: require-job-name, title: "Require a meaningful job name" }
  - { slug: cap-job-name-length, title: "Cap the length of job names" }
  - { slug: scale-time-limit-slow-partition, title: "Scale time limits on slower hardware partitions" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download require-ticket-in-comment.lua](/assets/slurm-lua/require-ticket-in-comment.lua){: .download-link} 56 lines, Lua 5.1 to 5.4.

```lua
--[[
  require-ticket-in-comment.lua
  Require a ticket number for restricted partitions

  Accept jobs in selected partitions only when the comment carries a ticket
  reference, tying each use of scarce hardware to an approved request.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-ticket-in-comment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local NEEDS_TICKET = { bigmem = true }
local TICKET_PATTERN = "HPC%-%d+" -- Lua pattern
local EXAMPLE = "HPC-1234"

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

local function check(job_desc, part_list, uid, job_rec)
  for _, name in ipairs(partitions_of(job_desc)) do
    if NEEDS_TICKET[name] and not (job_desc.comment or ""):match(TICKET_PATTERN) then
      return reject("Partition %s needs an approved request. Add --comment=%s", name, EXAMPLE)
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
| `NEEDS_TICKET` | `{ bigmem = true }` |  |
| `TICKET_PATTERN` | `"HPC%-%d+"` | Lua pattern |
| `EXAMPLE` | `"HPC-1234"` |  |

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
| partition = "bigmem" | rejected (slurm.ERROR) |
| partition = "bigmem"; comment = "see HPC-2211" | accepted |
| partition = "batch" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
