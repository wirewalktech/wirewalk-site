---
layout: script
title: "Replace awkward characters in job names"
seo_title: "Replace awkward characters in job names - Slurm job_submit.lua"
description: "Replace spaces, quotes and shell metacharacters in job names with underscores, so names are safe in file patterns (%x), CSV exports and monitoring queries."
summary: "Replace spaces, quotes and shell metacharacters in job names with underscores, so names are safe in file patterns (%x), CSV exports and monitoring queries."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "sanitize-job-name.lua"
download: /assets/slurm-lua/sanitize-job-name.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua replace awkward characters in job names", "slurm job names, comments and mail", "sanitize job name"]
related:
  - { slug: prefix-job-name-with-account, title: "Prefix job names with the account" }
  - { slug: strip-mail-for-large-arrays, title: "Turn off email for large job arrays" }
  - { slug: restrict-mail-domains, title: "Allow job email only to approved domains" }
  - { slug: default-mail-domain, title: "Complete bare user names in --mail-user" }
  - { slug: allow-gpu-types-list, title: "Reject unknown GPU model names" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download sanitize-job-name.lua](/assets/slurm-lua/sanitize-job-name.lua){: .download-link} 34 lines, Lua 5.1 to 5.4.

```lua
--[[
  sanitize-job-name.lua
  Replace awkward characters in job names

  Replace spaces, quotes and shell metacharacters in job names with
  underscores, so names are safe in file patterns (%x), CSV exports and
  monitoring queries.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/sanitize-job-name/
  Wirewalk Advisory. Provided as is, without warranty.
]]


local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.name
  if name == nil then return slurm.SUCCESS end
  local clean = name:gsub("[^%w%._%-%+=:@]", "_")
  if clean ~= name then job_desc.name = clean end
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
| name = "my job (v2); rm -rf" | accepted; name = "my_job__v2___rm_-rf" |
| name = "relax-Si64_v2.1" | accepted; name = "relax-Si64_v2.1" |
| a request with nothing set | accepted |

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
