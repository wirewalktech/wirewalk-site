---
layout: script
title: "Send mail on failure when an address is given"
seo_title: "Send mail on failure when an address is given (job_submit.lua)"
description: "Turn on failure notifications for jobs that set --mail-user but no --mail-type. The user clearly wanted mail and otherwise gets none."
summary: "Turn on failure notifications for jobs that set --mail-user but no --mail-type. The user clearly wanted mail and otherwise gets none."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "default-mail-on-failure.lua"
download: /assets/slurm-lua/default-mail-on-failure.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua send mail on failure when an address is given", "slurm job names, comments and mail", "default mail on failure"]
related:
  - { slug: disable-job-mail, title: "Disable job email notifications" }
  - { slug: validate-mail-address, title: "Validate --mail-user address syntax" }
  - { slug: cap-mail-recipients, title: "Limit the number of --mail-user recipients" }
  - { slug: drop-begin-mail-for-short-jobs, title: "Skip start notifications for short jobs" }
  - { slug: route-gpu-jobs-to-gpu-partition, title: "Send GPU jobs to the GPU partition automatically" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download default-mail-on-failure.lua](/assets/slurm-lua/default-mail-on-failure.lua){: .download-link} 32 lines, Lua 5.1 to 5.4.

```lua
--[[
  default-mail-on-failure.lua
  Send mail on failure when an address is given

  Turn on failure notifications for jobs that set --mail-user but no
  --mail-type. The user clearly wanted mail and otherwise gets none.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-mail-on-failure/
  Wirewalk Advisory. Provided as is, without warranty.
]]


local function check(job_desc, part_list, uid, job_rec)
  if job_desc.mail_user ~= nil and (job_desc.mail_type == 0 or job_desc.mail_type == slurm.NO_VAL16) then
    job_desc.mail_type = slurm.MAIL_JOB_FAIL + slurm.MAIL_JOB_END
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

## Behavior

How the script responds to typical requests.

| Given | Result |
|---|---|
| mail_user = "a@example.org" | accepted; mail_type = 6 |
| mail_user = "a@example.org"; mail_type = 1 | accepted; mail_type = 1 |
| a request with nothing set | accepted; mail_type left unset |

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
