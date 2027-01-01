---
layout: script
title: "Make jobs in the preemptible QOS requeueable"
seo_title: "Make jobs in the preemptible QOS requeueable (job_submit.lua)"
description: "Turn on requeue for jobs in the preemptible QOS that did not choose. Preempted jobs then go back in the queue instead of being cancelled and lost."
summary: "Turn on requeue for jobs in the preemptible QOS that did not choose. Preempted jobs then go back in the queue instead of being cancelled and lost."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: accounts
category_title: "Accounts, QOS and WCKeys"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "preemptible-qos-requires-requeue.lua"
download: /assets/slurm-lua/preemptible-qos-requires-requeue.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua make jobs in the preemptible qos requeueable", "slurm accounts, qos and wckeys", "preemptible qos requires requeue"]
related:
  - { slug: block-root-account, title: "Block user jobs charged to the root account" }
  - { slug: pick-highest-priority-qos, title: "Pick the user's highest-priority QOS automatically" }
  - { slug: require-account, title: "Require an explicit account on every job" }
  - { slug: default-account-by-gid, title: "Set the account from the primary group id" }
  - { slug: add-scavenger-partition, title: "Add a preemptible partition to requeueable jobs" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download preemptible-qos-requires-requeue.lua](/assets/slurm-lua/preemptible-qos-requires-requeue.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  preemptible-qos-requires-requeue.lua
  Make jobs in the preemptible QOS requeueable

  Turn on requeue for jobs in the preemptible QOS that did not choose.
  Preempted jobs then go back in the queue instead of being cancelled and
  lost.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/preemptible-qos-requires-requeue/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCAVENGER_QOS = "scavenger"

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.qos == SCAVENGER_QOS and job_desc.requeue == slurm.NO_VAL16 then
    job_desc.requeue = 1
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
| `SCAVENGER_QOS` | `"scavenger"` |  |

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
| qos = "scavenger" | accepted; requeue = 1 |
| qos = "scavenger"; requeue = 0 | accepted; requeue = 0 |
| qos = "normal" | accepted; requeue left unset |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
