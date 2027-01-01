---
layout: script
title: "Check the license server before starting licensed jobs"
seo_title: "Check the license server before starting licensed jobs"
description: "For jobs that hold a Slurm license, confirm the real license server answers before the job starts."
summary: "For jobs that hold a Slurm license, confirm the real license server answers before the job starts. If it does not, the job is requeued and held instead of crashing at launch."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: controller-hooks
category_title: "Controller prolog and epilog"
kind_label: "Slurm PrologSlurmctld in Lua"
code_language: lua
filename: "prologslurmctld-check-license-server.lua"
download: /assets/slurm-lua/prologslurmctld-check-license-server.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prologslurmctld lua check the license server before starting licensed jobs", "slurm controller prolog and epilog", "prologslurmctld check license server"]
related:
  - { slug: epilogslurmctld-log-end, title: "Log every job end from the controller" }
  - { slug: epilogslurmctld-remove-shared-scratch, title: "Remove the per-job shared scratch directory" }
  - { slug: epilogslurmctld-notify-webhook, title: "Post failed jobs to a chat webhook" }
  - { slug: epilogslurmctld-archive-job-script, title: "Archive each batch script when the job ends" }
  - { slug: require-license-for-application, title: "Require a license request for licensed software" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller before the job starts. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prologslurmctld-check-license-server.lua](/assets/slurm-lua/prologslurmctld-check-license-server.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prologslurmctld-check-license-server.lua
  Check the license server before starting licensed jobs

  For jobs that hold a Slurm license, confirm the real license server
  answers before the job starts. If it does not, the job is requeued and
  held instead of crashing at launch.

  Standalone Lua program for Slurm PrologSlurmctld.
  It runs as SlurmUser on the controller before the job starts.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prologslurmctld-check-license-server/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CHECKS = {                                   -- license name -> command that exits 0 when the server is healthy
  matlab = "/apps/flexlm/lmstat -c 27000@lic1 -a",
}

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

local licenses = env("SLURM_JOB_LICENSES", "")
for name, check in pairs(CHECKS) do
  if licenses:find(name, 1, true) and not run(check .. " >/dev/null 2>&1") then
    run(string.format("logger -t prologslurmctld 'license server check failed for %s, job %s requeued'", name, env("SLURM_JOB_ID", "?")))
    os.exit(1)
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `CHECKS` | `table, see script` | license name -> command that exits 0 when the server is healthy |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
PrologSlurmctld=/etc/slurm/prologslurmctld-check-license-server.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_LICENSES=matlab:1 | exit 0; runs `lmstat -c 27000@lic1` |
| SLURM_JOB_LICENSES=matlab:1; `lmstat` exits 1 | exit 1; runs `license server check failed for matlab, job 4242 requeued` |
| a normal job environment | exit 0; does not run `lmstat` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.
- Needs a Lua interpreter on the controller host.

{% endraw %}
