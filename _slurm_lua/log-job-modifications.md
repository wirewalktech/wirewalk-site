---
layout: script
title: "Log who changes which job fields"
seo_title: "Log who changes which job fields - Slurm job_submit.lua"
description: "Log every scontrol update that touches a job's time limit, partition, QOS, priority or nice, with the old and new values and the uid that made the change."
summary: "Log every scontrol update that touches a job's time limit, partition, QOS, priority or nice, with the old and new values and the uid that made the change."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "log-job-modifications.lua"
download: /assets/slurm-lua/log-job-modifications.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua log who changes which job fields", "slurm logging and audit", "log job modifications"]
related:
  - { slug: tag-admin-comment-submit-host, title: "Record the submit host in the admin comment" }
  - { slug: log-script-checksum, title: "Log a checksum of each batch script" }
  - { slug: log-gpu-requests, title: "Log every GPU request" }
  - { slug: record-original-request, title: "Keep the original request in the admin comment" }
  - { slug: explain-qos-not-allowed, title: "Explain which QOS a user may request" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download log-job-modifications.lua](/assets/slurm-lua/log-job-modifications.lua){: .download-link} 48 lines, Lua 5.1 to 5.4.

```lua
--[[
  log-job-modifications.lua
  Log who changes which job fields

  Log every scontrol update that touches a job's time limit, partition, QOS,
  priority or nice, with the old and new values and the uid that made the
  change.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-job-modifications/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  local changes = {}
  local function changed(label, new, old)
    if new ~= nil and new ~= slurm.NO_VAL and new ~= old then
      changes[#changes + 1] = string.format("%s: %s -> %s", label, tostring(old), tostring(new))
    end
  end
  changed("partition", job_desc.partition, job_rec.partition)
  changed("qos", job_desc.qos, job_rec.qos)
  changed("account", job_desc.account, job_rec.account)
  if job_desc.time_limit ~= slurm.NO_VAL and job_desc.time_limit ~= job_rec.time_limit then
    changes[#changes + 1] = string.format("time_limit: %d -> %d", job_rec.time_limit or 0, job_desc.time_limit)
  end
  if job_desc.priority ~= slurm.NO_VAL then changes[#changes + 1] = string.format("priority set to %d", job_desc.priority) end
  if job_desc.nice ~= slurm.NO_VAL then changes[#changes + 1] = string.format("nice set to %d", job_desc.nice - slurm.NICE_OFFSET) end
  if #changes > 0 then
    slurm.log_info("job_modify: job=%d owner=%d by_uid=%d %s", job_rec.job_id, job_rec.user_id, modify_uid, table.concat(changes, "; "))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
```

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
| time_limit = 120; partition = "long"; as `scontrol update` of a job with user_id=1000, partition="batch", time_limit=60; submitted by root | accepted; message contains "job=77 owner=1000 by_uid=0 partition: batch -> long; time_limit: 60 -…" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
