---
layout: script
title: "Create a per-job directory on shared scratch"
seo_title: "Create a per-job directory on shared scratch"
description: "Create a job directory on the shared scratch filesystem from the controller before the job starts, so a multi-node job sees the same path on every node..."
summary: "Create a job directory on the shared scratch filesystem from the controller before the job starts, so a multi-node job sees the same path on every node from its first line."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: controller-hooks
category_title: "Controller prolog and epilog"
kind_label: "Slurm PrologSlurmctld in Lua"
code_language: lua
filename: "prologslurmctld-create-shared-scratch.lua"
download: /assets/slurm-lua/prologslurmctld-create-shared-scratch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prologslurmctld lua create a per-job directory on shared scratch", "slurm controller prolog and epilog", "prologslurmctld create shared scratch"]
related:
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
  - { slug: epilogslurmctld-log-end, title: "Log every job end from the controller" }
  - { slug: epilogslurmctld-remove-shared-scratch, title: "Remove the per-job shared scratch directory" }
  - { slug: epilogslurmctld-notify-webhook, title: "Post failed jobs to a chat webhook" }
  - { slug: prolog-create-job-scratch, title: "Create a per-job scratch directory in the Prolog" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller before the job starts. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prologslurmctld-create-shared-scratch.lua](/assets/slurm-lua/prologslurmctld-create-shared-scratch.lua){: .download-link} 49 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prologslurmctld-create-shared-scratch.lua
  Create a per-job directory on shared scratch

  Create a job directory on the shared scratch filesystem from the
  controller before the job starts, so a multi-node job sees the same path
  on every node from its first line.

  Standalone Lua program for Slurm PrologSlurmctld.
  It runs as SlurmUser on the controller before the job starts.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prologslurmctld-create-shared-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/scratch/jobs" -- per-user directories here must already exist and belong to the users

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

local job, user = env("SLURM_JOB_ID"), env("SLURM_JOB_USER")
if not (safe_id(job) and safe_id(user)) then os.exit(0) end
local dir = string.format("%s/%s/%s", ROOT, user, job)
if not run("mkdir -p -m 0700 " .. dir) then
  run(string.format("logger -t prologslurmctld 'cannot create %s'", dir))
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ROOT` | `"/scratch/jobs"` | per-user directories here must already exist and belong to the users |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
PrologSlurmctld=/etc/slurm/prologslurmctld-create-shared-scratch.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `mkdir -p -m 0700 /scratch/jobs/alice/4242` |
| a normal job environment; `mkdir` exits 1 | exit 1 |
| SLURM_JOB_USER=a b | exit 0; does not run `mkdir` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Exits non-zero when the directory cannot be made, which requeues the job held. That is the safe outcome when scratch is down.
- SlurmUser creates the directory. Use a setgid parent or default ACLs so the job owner can write to it.
- Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.
- Needs a Lua interpreter on the controller host.

{% endraw %}
