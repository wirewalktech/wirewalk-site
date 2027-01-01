---
layout: script
title: "Remove the per-job shared scratch directory"
seo_title: "Remove the per-job shared scratch directory"
description: "Delete the job's directory on shared scratch from the controller once the job has ended. Runs once per job no matter how many nodes it used."
summary: "Delete the job's directory on shared scratch from the controller once the job has ended. Runs once per job no matter how many nodes it used."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: controller-hooks
category_title: "Controller prolog and epilog"
kind_label: "Slurm EpilogSlurmctld in Lua"
code_language: lua
filename: "epilogslurmctld-remove-shared-scratch.lua"
download: /assets/slurm-lua/epilogslurmctld-remove-shared-scratch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilogslurmctld lua remove the per-job shared scratch directory", "slurm controller prolog and epilog", "epilogslurmctld remove shared scratch"]
related:
  - { slug: epilogslurmctld-notify-webhook, title: "Post failed jobs to a chat webhook" }
  - { slug: epilogslurmctld-archive-job-script, title: "Archive each batch script when the job ends" }
  - { slug: prologslurmctld-log-start, title: "Log every job start from the controller" }
  - { slug: prologslurmctld-create-shared-scratch, title: "Create a per-job directory on shared scratch" }
  - { slug: epilog-remove-job-scratch, title: "Remove the per-job scratch directory in the Epilog" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilogslurmctld-remove-shared-scratch.lua](/assets/slurm-lua/epilogslurmctld-remove-shared-scratch.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilogslurmctld-remove-shared-scratch.lua
  Remove the per-job shared scratch directory

  Delete the job's directory on shared scratch from the controller once the
  job has ended. Runs once per job no matter how many nodes it used.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-remove-shared-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/scratch/jobs"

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
run(string.format("rm -rf --one-file-system %s/%s/%s &", ROOT, user, job))
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ROOT` | `"/scratch/jobs"` |  |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
EpilogSlurmctld=/etc/slurm/epilogslurmctld-remove-shared-scratch.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `rm -rf --one-file-system /scratch/jobs/alice/4242 &` |
| SLURM_JOB_ID=.. | exit 0; does not run `rm -rf` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The removal runs in the background so a large directory does not hold up the controller.
- Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.
- Needs a Lua interpreter on the controller host.

{% endraw %}
