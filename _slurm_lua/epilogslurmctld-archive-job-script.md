---
layout: script
title: "Archive each batch script when the job ends"
seo_title: "Archive each batch script when the job ends"
description: "Save the batch script of every finished job into a dated archive directory using scontrol write batch_script."
summary: "Save the batch script of every finished job into a dated archive directory using scontrol write batch_script. Support staff can then read exactly what a user ran."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: controller-hooks
category_title: "Controller prolog and epilog"
kind_label: "Slurm EpilogSlurmctld in Lua"
code_language: lua
filename: "epilogslurmctld-archive-job-script.lua"
download: /assets/slurm-lua/epilogslurmctld-archive-job-script.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilogslurmctld lua archive each batch script when the job ends", "slurm controller prolog and epilog", "epilogslurmctld archive job script"]
related:
  - { slug: prologslurmctld-log-start, title: "Log every job start from the controller" }
  - { slug: prologslurmctld-create-shared-scratch, title: "Create a per-job directory on shared scratch" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
  - { slug: epilogslurmctld-log-end, title: "Log every job end from the controller" }
  - { slug: inject-script-preamble, title: "Insert a site preamble into every batch script" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilogslurmctld-archive-job-script.lua](/assets/slurm-lua/epilogslurmctld-archive-job-script.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilogslurmctld-archive-job-script.lua
  Archive each batch script when the job ends

  Save the batch script of every finished job into a dated archive directory
  using scontrol write batch_script. Support staff can then read exactly
  what a user ran.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-archive-job-script/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ARCHIVE = "/var/spool/slurm/job_scripts"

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
local dir = ARCHIVE .. "/" .. os.date("%Y-%m-%d")
run("mkdir -p -m 0750 " .. dir)
run(string.format("scontrol write batch_script %s %s/%s.sh >/dev/null 2>&1", job, dir, job))
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ARCHIVE` | `"/var/spool/slurm/job_scripts"` |  |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
EpilogSlurmctld=/etc/slurm/epilogslurmctld-archive-job-script.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `mkdir -p -m 0750 /var/spool/slurm/job_scripts/2027-01-01`; runs `scontrol write batch_script 4242 /var/spool/slurm/job_scripts/2027-01-01/4242…` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Scripts can contain credentials. Restrict the archive directory and set a retention period.
- AccountingStoreFlags=job_script stores scripts in the database instead, if you run slurmdbd.
- Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.
- Needs a Lua interpreter on the controller host.

{% endraw %}
