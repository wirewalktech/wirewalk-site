---
layout: script
title: "Accept jobs only from approved submit hosts"
seo_title: "Accept jobs only from approved submit hosts (job_submit.lua)"
description: "Reject submissions that do not come from a login node, matched by host name pattern. Stops jobs being launched from personal workstations that happen to..."
summary: "Reject submissions that do not come from a login node, matched by host name pattern. Stops jobs being launched from personal workstations that happen to have a slurm.conf."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: users-access
category_title: "User and group access"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-submit-hosts.lua"
download: /assets/slurm-lua/restrict-submit-hosts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua accept jobs only from approved submit hosts", "slurm user and group access", "restrict submit hosts"]
related:
  - { slug: block-root-jobs, title: "Block jobs submitted as root" }
  - { slug: block-system-uids, title: "Block jobs from system accounts" }
  - { slug: rate-limit-submissions, title: "Rate-limit job submissions per user" }
  - { slug: cap-queued-jobs-per-user, title: "Cap pending and running jobs per user" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-submit-hosts.lua](/assets/slurm-lua/restrict-submit-hosts.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-submit-hosts.lua
  Accept jobs only from approved submit hosts

  Reject submissions that do not come from a login node, matched by host
  name pattern. Stops jobs being launched from personal workstations that
  happen to have a slurm.conf.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-submit-hosts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED_HOSTS = { "^login%d+", "^node%d+", "^ood%-" } -- Lua patterns; include compute nodes if jobs may submit jobs

-- Fail with a specific Slurm error code and a message for the user.
local function reject_with(code, fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return code
end

local function check(job_desc, part_list, uid, job_rec)
  local host = job_desc.alloc_node
  if host == nil then return slurm.SUCCESS end
  for _, pattern in ipairs(ALLOWED_HOSTS) do
    if host:match(pattern) then return slurm.SUCCESS end
  end
  return reject_with(slurm.ESLURM_ACCESS_DENIED, "Jobs must be submitted from a login node, not from %s.", host)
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
| `ALLOWED_HOSTS` | `{ "^login%d+", "^node%d+", "^ood%-" }` | Lua patterns; include compute nodes if jobs may submit jobs |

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
| alloc_node = "desktop-17" | rejected (slurm.ESLURM_ACCESS_DENIED) |
| alloc_node = "login02" | accepted |
| alloc_node = "node033" | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- alloc_node is reported by the client. Treat this as hygiene; real enforcement belongs in the network and munge key distribution.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
