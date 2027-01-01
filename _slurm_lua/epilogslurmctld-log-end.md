---
layout: script
title: "Log every job end from the controller"
seo_title: "Log every job end from the controller (Slurm EpilogSlurmctld)"
description: "Append a line per finished job to a controller-side log with its exit code. Completes the pair with the start log for a simple timeline of the cluster."
summary: "Append a line per finished job to a controller-side log with its exit code. Completes the pair with the start log for a simple timeline of the cluster."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: controller-hooks
category_title: "Controller prolog and epilog"
kind_label: "Slurm EpilogSlurmctld in Lua"
code_language: lua
filename: "epilogslurmctld-log-end.lua"
download: /assets/slurm-lua/epilogslurmctld-log-end.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilogslurmctld lua log every job end from the controller", "slurm controller prolog and epilog", "epilogslurmctld log end"]
related:
  - { slug: epilogslurmctld-remove-shared-scratch, title: "Remove the per-job shared scratch directory" }
  - { slug: epilogslurmctld-notify-webhook, title: "Post failed jobs to a chat webhook" }
  - { slug: epilogslurmctld-archive-job-script, title: "Archive each batch script when the job ends" }
  - { slug: prologslurmctld-log-start, title: "Log every job start from the controller" }
  - { slug: strigger-ctld-failover-notify, title: "strigger program: alert on controller failover" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilogslurmctld-log-end.lua](/assets/slurm-lua/epilogslurmctld-log-end.lua){: .download-link} 35 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilogslurmctld-log-end.lua
  Log every job end from the controller

  Append a line per finished job to a controller-side log with its exit
  code. Completes the pair with the start log for a simple timeline of the
  cluster.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-log-end/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/job_ends.log"

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local fh = io.open(LOG_FILE, "a")
if fh ~= nil then
  fh:write(string.format("%s END job=%s user=%s partition=%s exit=%s nodes=%s\n", os.date("%Y-%m-%dT%H:%M:%S"), env("SLURM_JOB_ID", "?"),
                         env("SLURM_JOB_USER", "?"), env("SLURM_JOB_PARTITION", "?"), env("SLURM_JOB_EXIT_CODE2", "?"), env("SLURM_JOB_NODELIST", "?")))
  fh:close()
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/job_ends.log"` |  |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
EpilogSlurmctld=/etc/slurm/epilogslurmctld-log-end.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_EXIT_CODE2=1:0 | exit 0; writes "END job=4242 user=alice partition=batch exit=1:0 nodes=node[001-002]" to /var/log/slurm/job_ends.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.
- Needs a Lua interpreter on the controller host.

{% endraw %}
