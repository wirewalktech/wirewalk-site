---
layout: script
title: "Return the CPU governor to powersave after a job"
seo_title: "Return the CPU governor to powersave after a job"
description: "Switch the CPU governor back to an energy-saving setting when the last job leaves the node. The counterpart of a Prolog that sets performance."
summary: "Switch the CPU governor back to an energy-saving setting when the last job leaves the node. The counterpart of a Prolog that sets performance."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-restore-cpu-governor.lua"
download: /assets/slurm-lua/epilog-restore-cpu-governor.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua return the cpu governor to powersave after a job", "slurm epilog programs", "epilog restore cpu governor"]
related:
  - { slug: epilog-remove-job-scratch, title: "Remove the per-job scratch directory in the Epilog" }
  - { slug: epilog-kill-user-processes, title: "Kill leftover processes when a user's last job ends" }
  - { slug: epilog-clean-tmp, title: "Remove a user's files from /tmp after their last job" }
  - { slug: epilog-clean-dev-shm, title: "Clear a user's /dev/shm files after their last job" }
  - { slug: warn-late-sbatch-directives, title: "Warn about #SBATCH lines after the first command" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-restore-cpu-governor.lua](/assets/slurm-lua/epilog-restore-cpu-governor.lua){: .download-link} 51 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-restore-cpu-governor.lua
  Return the CPU governor to powersave after a job

  Switch the CPU governor back to an energy-saving setting when the last job
  leaves the node. The counterpart of a Prolog that sets performance.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-restore-cpu-governor/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local IDLE_GOVERNOR = "powersave"

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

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

local node = env("SLURMD_NODENAME") or sh("hostname -s")
local job = env("SLURM_JOB_ID", "")
for other in sh(string.format("squeue -h -o %%A -w %s -t running", node)):gmatch("%d+") do
  if other ~= job then os.exit(0) end
end
run("cpupower frequency-set -g " .. IDLE_GOVERNOR .. " >/dev/null")
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `IDLE_GOVERNOR` | `"powersave"` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-restore-cpu-governor.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h` prints "4242" | exit 0; runs `cpupower frequency-set -g powersave` |
| `squeue -h` prints "4242\n4243" | exit 0; does not run `cpupower` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
