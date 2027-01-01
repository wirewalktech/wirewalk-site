---
layout: script
title: "Reject batch scripts that launch crypto miners"
seo_title: "Reject batch scripts that launch crypto miners"
description: "Reject scripts naming well-known mining programs or pool protocols, and log the attempt with the user name."
summary: "Reject scripts naming well-known mining programs or pool protocols, and log the attempt with the user name. A tripwire for compromised accounts as much as for misuse."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: script-checks
category_title: "Batch script checks"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "block-crypto-miners.lua"
download: /assets/slurm-lua/block-crypto-miners.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua reject batch scripts that launch crypto miners", "slurm batch script checks", "block crypto miners"]
related:
  - { slug: block-sbatch-wrap, title: "Block sbatch --wrap submissions" }
  - { slug: warn-hardcoded-tmp, title: "Warn about hard-coded /tmp paths in scripts" }
  - { slug: warn-self-resubmitting-scripts, title: "Flag batch scripts that resubmit themselves" }
  - { slug: warn-unlimited-core-dumps, title: "Warn when scripts enable unlimited core dumps" }
  - { slug: cli-block-scripts-from-tmp, title: "Refuse batch scripts stored in /tmp" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download block-crypto-miners.lua](/assets/slurm-lua/block-crypto-miners.lua){: .download-link} 53 lines, Lua 5.1 to 5.4.

```lua
--[[
  block-crypto-miners.lua
  Reject batch scripts that launch crypto miners

  Reject scripts naming well-known mining programs or pool protocols, and
  log the attempt with the user name. A tripwire for compromised accounts as
  much as for misuse.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-crypto-miners/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SIGNATURES = { "xmrig", "minerd", "cpuminer", "stratum+tcp://", "ethminer", "nicehash" }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local lower = job_desc.script:lower()
  for _, word in ipairs(SIGNATURES) do
    if lower:find(word, 1, true) then
      slurm.log_error("job_submit: possible miner from user %s (uid %d): matched '%s'", tostring(job_desc.user_name), uid, word)
      return reject("This job was rejected by site policy. Contact the HPC team if you think this is a mistake.")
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
| `SIGNATURES` | `{ "xmrig", "minerd", "cpuminer", "stratum+tcp://", "ethmine…` |  |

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
| script = "#!/bin/bash\n./xmrig -o stratum+tcp://pool:3333…" | rejected (slurm.ERROR) |
| script = "#!/bin/bash\n./simulate\n" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Trivial to evade by renaming the binary. Its value is the log line when someone does not bother.
- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
