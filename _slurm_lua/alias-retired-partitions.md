---
layout: script
title: "Rewrite retired partition names to new ones"
seo_title: "Rewrite retired partition names to new ones (job_submit.lua)"
description: "Map old partition names onto their replacements at submit time, with a notice. Lets you rename or merge partitions without breaking every user script on..."
summary: "Map old partition names onto their replacements at submit time, with a notice. Lets you rename or merge partitions without breaking every user script on the same day."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: partitions
category_title: "Partition routing"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "alias-retired-partitions.lua"
download: /assets/slurm-lua/alias-retired-partitions.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua rewrite retired partition names to new ones", "slurm partition routing", "alias retired partitions"]
related:
  - { slug: default-partition-by-account, title: "Choose the default partition from the account" }
  - { slug: default-partition-by-submit-host, title: "Choose the default partition from the submit host" }
  - { slug: warn-partition-down, title: "Warn when a job targets a partition that is down" }
  - { slug: route-serial-jobs, title: "Route single-core jobs to a serial partition" }
  - { slug: translate-feature-aliases, title: "Translate old feature names to current ones" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download alias-retired-partitions.lua](/assets/slurm-lua/alias-retired-partitions.lua){: .download-link} 58 lines, Lua 5.1 to 5.4.

```lua
--[[
  alias-retired-partitions.lua
  Rewrite retired partition names to new ones

  Map old partition names onto their replacements at submit time, with a
  notice. Lets you rename or merge partitions without breaking every user
  script on the same day.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/alias-retired-partitions/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALIASES = { normal = "batch", k80 = "gpu" } -- old name -> new name

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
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
  local names, changed = partitions_of(job_desc), false
  for i, name in ipairs(names) do
    if ALIASES[name] then
      note("Partition '%s' was renamed to '%s'. Please update your script.", name, ALIASES[name])
      names[i] = ALIASES[name]
      changed = true
    end
  end
  if changed then job_desc.partition = table.concat(names, ",") end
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
| `ALIASES` | `{ normal = "batch", k80 = "gpu" }` | old name -> new name |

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
| partition = "normal" | accepted; partition = "batch" |
| partition = "k80,debug" | accepted; partition = "gpu,debug" |
| partition = "batch" | accepted; partition = "batch" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
