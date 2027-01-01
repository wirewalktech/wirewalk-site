---
layout: script
title: "Allow OCI container bundles only from approved paths"
seo_title: "Allow OCI container bundles only from approved paths"
description: "Accept --container only when the bundle path is under an approved directory. Keeps container jobs on vetted images stored on a filesystem the compute..."
summary: "Accept --container only when the bundle path is under an approved directory. Keeps container jobs on vetted images stored on a filesystem the compute nodes can read."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: special-flags
category_title: "Containers, burst buffers and special flags"
kind_label: "Slurm job_submit/lua script"
code_language: lua
filename: "restrict-container-paths.lua"
download: /assets/slurm-lua/restrict-container-paths.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm job_submit lua allow oci container bundles only from approved paths", "slurm containers, burst buffers and special flags", "restrict container paths"]
related:
  - { slug: block-burst-buffer-requests, title: "Restrict burst buffer requests to approved accounts" }
  - { slug: block-clusters-option, title: "Block --clusters on single-cluster sites" }
  - { slug: block-delay-boot, title: "Block --delay-boot requests" }
  - { slug: block-network-option, title: "Block the --network option" }
  - { slug: restrict-shebang-interpreters, title: "Allow only approved script interpreters" }
---
{% raw %}
## Where it runs

This is a `job_submit/lua` script. slurmctld calls `slurm_job_submit()` for every sbatch, salloc and srun allocation request and `slurm_job_modify()` for every `scontrol update`, before the job is queued. It runs inside the controller, so it cannot be bypassed from the client side.

## The script

[Download restrict-container-paths.lua](/assets/slurm-lua/restrict-container-paths.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
--[[
  restrict-container-paths.lua
  Allow OCI container bundles only from approved paths

  Accept --container only when the bundle path is under an approved
  directory. Keeps container jobs on vetted images stored on a filesystem
  the compute nodes can read.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-container-paths/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED_PREFIXES = { "/apps/containers/", "/projects/" }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local bundle = job_desc.container
  if bundle == nil then return slurm.SUCCESS end
  for _, prefix in ipairs(ALLOWED_PREFIXES) do
    if bundle:sub(1, #prefix) == prefix and not bundle:find("..", 1, true) then return slurm.SUCCESS end
  end
  return reject("Container bundles must be under %s (got %s).", table.concat(ALLOWED_PREFIXES, " or "), bundle)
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
| `ALLOWED_PREFIXES` | `{ "/apps/containers/", "/projects/" }` |  |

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
| container = "/home/alice/bundle" | rejected (slurm.ERROR) |
| container = "/apps/containers/../../etc" | rejected (slurm.ERROR) |
| container = "/apps/containers/pytorch" | accepted |
| a request with nothing set | accepted |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above, plus generic smoke requests. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- `slurm_job_modify` passes changes through. If users must not be able to get around the rule with `scontrol update`, add the same check there.

{% endraw %}
