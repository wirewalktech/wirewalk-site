---
layout: script
title: "Translate old feature names to current ones"
seo_title: "Translate old feature names to current ones (job_submit.lua)"
description: "Rewrite retired feature names in --constraint to their replacements, so scripts written for the previous hardware generation keep working after a refresh."
summary: "Rewrite retired feature names in --constraint to their replacements, so scripts written for the previous hardware generation keep working after a refresh."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: features
category_title: "Constraints, features and node selection"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "translate-feature-aliases.lua"
download: /assets/slurm-lua/translate-feature-aliases.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua translate old feature names to current ones", "slurm constraints, features and node selection", "translate feature aliases"]
related:
  - { slug: exclusive-for-wide-jobs, title: "Make wide jobs exclusive automatically" }
  - { slug: block-exclusive-small-jobs, title: "Reject --exclusive on small jobs" }
  - { slug: block-oversubscribe, title: "Reject --oversubscribe requests" }
  - { slug: default-exclusive-user, title: "Share nodes only between one user's jobs" }
  - { slug: alias-retired-partitions, title: "Rewrite retired partition names to new ones" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download translate-feature-aliases.lua](/assets/slurm-lua/translate-feature-aliases.lua){: .download-link} 38 lines, Lua 5.1 to 5.4.

```lua
--[[
  translate-feature-aliases.lua
  Translate old feature names to current ones

  Rewrite retired feature names in --constraint to their replacements, so
  scripts written for the previous hardware generation keep working after a
  refresh.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/translate-feature-aliases/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALIASES = { broadwell = "skylake", k80 = "t4", opa = "ib" } -- old -> new

local function check(job_desc, part_list, uid, job_rec)
  local want = job_desc.features
  if want == nil then return slurm.SUCCESS end
  local rewritten = want:gsub("[%a_][%w_%-%.]*", function(name) return ALIASES[name] or name end)
  if rewritten ~= want then job_desc.features = rewritten end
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
| `ALIASES` | `{ broadwell = "skylake", k80 = "t4", opa = "ib" }` | old -> new |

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
| features = "broadwell&opa" | accepted; features = "skylake&ib" |
| features = "icelake" | accepted; features = "icelake" |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
