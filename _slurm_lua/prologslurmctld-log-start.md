---
layout: script
title: "Log every job start from the controller"
seo_title: "Log every job start from the controller"
description: "Append a line to a controller-side log each time a job is about to start, with its nodes, partition and account."
summary: "Append a line to a controller-side log each time a job is about to start, with its nodes, partition and account. One file to tail for a live view of what the cluster is launching."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: controller-hooks
category_title: "Controller prolog and epilog"
kind_label: "Slurm PrologSlurmctld in Lua"
code_language: lua
filename: "prologslurmctld-log-start.lua"
download: /assets/slurm-lua/prologslurmctld-log-start.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prologslurmctld lua log every job start from the controller", "slurm controller prolog and epilog", "prologslurmctld log start"]
related:
  - { slug: prologslurmctld-create-shared-scratch, title: "Create a per-job directory on shared scratch" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
  - { slug: epilogslurmctld-log-end, title: "Log every job end from the controller" }
  - { slug: epilogslurmctld-remove-shared-scratch, title: "Remove the per-job shared scratch directory" }
  - { slug: drop-begin-mail-for-short-jobs, title: "Skip start notifications for short jobs" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller before the job starts. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prologslurmctld-log-start.lua](/assets/slurm-lua/prologslurmctld-log-start.lua){: .download-link} 36 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prologslurmctld-log-start.lua
  Log every job start from the controller

  Append a line to a controller-side log each time a job is about to start,
  with its nodes, partition and account. One file to tail for a live view of
  what the cluster is launching.

  Standalone Lua program for Slurm PrologSlurmctld.
  It runs as SlurmUser on the controller before the job starts.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prologslurmctld-log-start/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/job_starts.log"

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local fh = io.open(LOG_FILE, "a")
if fh ~= nil then
  fh:write(string.format("%s START job=%s user=%s account=%s partition=%s nodes=%s name=%s\n", os.date("%Y-%m-%dT%H:%M:%S"),
                         env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"), env("SLURM_JOB_ACCOUNT", "?"),
                         env("SLURM_JOB_PARTITION", "?"), env("SLURM_JOB_NODELIST", "?"), env("SLURM_JOB_NAME", "?")))
  fh:close()
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/job_starts.log"` |  |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
PrologSlurmctld=/etc/slurm/prologslurmctld-log-start.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; writes "START job=4242 user=alice account=physics partition=batch nodes=node[…" to /var/log/slurm/job_starts.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A PrologSlurmctld that exits non-zero requeues the job in held state. This script always exits 0.
- Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.
- Needs a Lua interpreter on the controller host.

{% endraw %}
