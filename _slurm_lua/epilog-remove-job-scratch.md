---
layout: script
title: "Remove the per-job scratch directory in the Epilog"
seo_title: "Remove the per-job scratch directory in the Epilog"
description: "Delete the job's private directory on node-local scratch when the job ends. The counterpart of the Prolog that creates it."
summary: "Delete the job's private directory on node-local scratch when the job ends. The counterpart of the Prolog that creates it."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-remove-job-scratch.lua"
download: /assets/slurm-lua/epilog-remove-job-scratch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua remove the per-job scratch directory in the epilog", "slurm epilog programs", "epilog remove job scratch"]
related:
  - { slug: epilog-kill-user-processes, title: "Kill leftover processes when a user's last job ends" }
  - { slug: epilog-clean-tmp, title: "Remove a user's files from /tmp after their last job" }
  - { slug: epilog-clean-dev-shm, title: "Clear a user's /dev/shm files after their last job" }
  - { slug: epilog-clean-sysv-ipc, title: "Remove leftover SysV IPC objects after a job" }
  - { slug: epilogslurmctld-remove-shared-scratch, title: "Remove the per-job shared scratch directory" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-remove-job-scratch.lua](/assets/slurm-lua/epilog-remove-job-scratch.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-remove-job-scratch.lua
  Remove the per-job scratch directory in the Epilog

  Delete the job's private directory on node-local scratch when the job
  ends. The counterpart of the Prolog that creates it.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-remove-job-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH_ROOT = "/local/scratch"

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local job = env("SLURM_JOB_ID")
if not safe_id(job) then os.exit(0) end
run(string.format("rm -rf --one-file-system %s/%s", SCRATCH_ROOT, job))
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SCRATCH_ROOT` | `"/local/scratch"` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-remove-job-scratch.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `rm -rf --one-file-system /local/scratch/4242` |
| SLURM_JOB_ID=../.. | exit 0; does not run `rm -rf` |
| no job environment | exit 0; does not run `rm -rf` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- An Epilog that exits non-zero drains the node. Keep clean-up steps tolerant of things that are already gone.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
