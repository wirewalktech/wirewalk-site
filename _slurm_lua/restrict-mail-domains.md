---
layout: script
title: "Allow job email only to approved domains"
seo_title: "Allow job email only to approved domains (job_submit.lua)"
description: "Reject --mail-user addresses outside the organization's domains, so the cluster cannot be used to send mail to arbitrary external addresses."
summary: "Reject --mail-user addresses outside the organization's domains, so the cluster cannot be used to send mail to arbitrary external addresses."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: naming-mail
category_title: "Job names, comments and mail"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-mail-domains.lua"
download: /assets/slurm-lua/restrict-mail-domains.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua allow job email only to approved domains", "slurm job names, comments and mail", "restrict mail domains"]
related:
  - { slug: default-mail-domain, title: "Complete bare user names in --mail-user" }
  - { slug: default-mail-on-failure, title: "Send mail on failure when an address is given" }
  - { slug: disable-job-mail, title: "Disable job email notifications" }
  - { slug: validate-mail-address, title: "Validate --mail-user address syntax" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-mail-domains.lua](/assets/slurm-lua/restrict-mail-domains.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-mail-domains.lua
  Allow job email only to approved domains

  Reject --mail-user addresses outside the organization's domains, so the
  cluster cannot be used to send mail to arbitrary external addresses.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-mail-domains/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DOMAINS = { ["example.org"] = true, ["students.example.org"] = true }
local DOMAIN_NAMES = "example.org"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- Split "a,b,c" into { "a", "b", "c" }.
local function split(str, sep)
  local out = {}
  if str == nil then return out end
  for item in string.gmatch(str, "[^" .. (sep or ",") .. "]+") do
    out[#out + 1] = item
  end
  return out
end

local function check(job_desc, part_list, uid, job_rec)
  local list = job_desc.mail_user
  if list == nil then return slurm.SUCCESS end
  for _, address in ipairs(split(list, ",")) do
    local domain = address:match("@(.+)$")
    if domain ~= nil and not DOMAINS[domain:lower()] then
      return reject("Job email can only go to %s addresses, not %s.", DOMAIN_NAMES, address)
    end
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
| `DOMAINS` | `{ ["example.org"] = true, ["students.example.org"] = true }` |  |
| `DOMAIN_NAMES` | `"example.org"` |  |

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
| mail_user = "alice@gmail.com" | rejected (slurm.ERROR) |
| mail_user = "alice@example.org,bob@evil.test" | rejected (slurm.ERROR) |
| mail_user = "alice@Example.org" | accepted |
| mail_user = "alice" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 5 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The rule is also applied in `slurm_job_modify`, so it holds for `scontrol update` as well as for new submissions.

{% endraw %}
