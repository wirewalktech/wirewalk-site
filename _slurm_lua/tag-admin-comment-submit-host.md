---
layout: script
title: "Record the submit host in the admin comment"
seo_title: "Record the submit host in the admin comment (job_submit.lua)"
description: "Store the submitting host and working directory in the job's admin comment, which is kept in accounting and cannot be edited by users."
summary: "Store the submitting host and working directory in the job's admin comment, which is kept in accounting and cannot be edited by users. Useful when tracing where a workflow came from."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: audit
category_title: "Logging and audit"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "tag-admin-comment-submit-host.lua"
download: /assets/slurm-lua/tag-admin-comment-submit-host.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua record the submit host in the admin comment", "slurm logging and audit", "tag admin comment submit host"]
related:
  - { slug: log-script-checksum, title: "Log a checksum of each batch script" }
  - { slug: log-gpu-requests, title: "Log every GPU request" }
  - { slug: record-original-request, title: "Keep the original request in the admin comment" }
  - { slug: log-submissions-to-jsonl, title: "Append submissions to a JSON lines file" }
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download tag-admin-comment-submit-host.lua](/assets/slurm-lua/tag-admin-comment-submit-host.lua){: .download-link} 37 lines, Lua 5.1 to 5.4.

```lua
--[[
  tag-admin-comment-submit-host.lua
  Record the submit host in the admin comment

  Store the submitting host and working directory in the job's admin
  comment, which is kept in accounting and cannot be edited by users. Useful
  when tracing where a workflow came from.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/tag-admin-comment-submit-host/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local tag = string.format("from=%s dir=%s", job_desc.alloc_node or "?", job_desc.work_dir or "?")
  if job_desc.admin_comment == nil then
    job_desc.admin_comment = tag
  else
    job_desc.admin_comment = job_desc.admin_comment .. " " .. tag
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
| alloc_node = "login02"; work_dir = "/scratch/a" | accepted; admin_comment = "from=login02 dir=/scratch/a" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Stored in the database only when AccountingStoreFlags includes job_comment (admin comment is saved with it in recent releases; check yours).
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
