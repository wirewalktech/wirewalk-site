---
layout: script
title: "Restrict burst buffer requests to approved accounts"
seo_title: "Restrict burst buffer requests to approved accounts"
description: "Reject burst buffer directives from accounts that have not been granted access to the fast storage tier."
summary: "Reject burst buffer directives from accounts that have not been granted access to the fast storage tier."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-burst-buffer-requests.lua"
download: /assets/slurm-lua/block-burst-buffer-requests.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua restrict burst buffer requests to approved accounts", "slurm containers, burst buffers and special flags", "block burst buffer requests"]
related:
  - { slug: block-clusters-option, title: "Block --clusters on single-cluster sites" }
  - { slug: block-delay-boot, title: "Block --delay-boot requests" }
  - { slug: block-network-option, title: "Block the --network option" }
  - { slug: restrict-scrontab-jobs, title: "Keep scrontab jobs small and short" }
  - { slug: restrict-gpu-type-by-account, title: "Restrict GPU models to certain accounts" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-burst-buffer-requests.lua](/assets/slurm-lua/block-burst-buffer-requests.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-burst-buffer-requests.lua
  Restrict burst buffer requests to approved accounts

  Reject burst buffer directives from accounts that have not been granted
  access to the fast storage tier.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-burst-buffer-requests/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BB_ACCOUNTS = { physics = true, ["ai-lab"] = true }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.burst_buffer == nil then return slurm.SUCCESS end
  local account = job_desc.account or job_desc.default_account or ""
  if not BB_ACCOUNTS[account] then
    return reject("Account %s does not have burst buffer access. Remove the #BB or #DW lines, or request access.", account)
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
| `BB_ACCOUNTS` | `{ physics = true, ["ai-lab"] = true }` |  |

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
| burst_buffer = "#DW jobdw capacity=100GB" | rejected (slurm.ERROR) |
| burst_buffer = "#DW jobdw capacity=100GB"; account = "physics" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
