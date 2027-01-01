---
layout: script
title: "Drain the node if local disk is full after a job"
seo_title: "Drain the node if local disk is full after a job"
description: "Check local scratch after each job and drain the node when it is nearly full, so the next job is not started on a node that cannot write temporary files."
summary: "Check local scratch after each job and drain the node when it is nearly full, so the next job is not started on a node that cannot write temporary files."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-drain-on-full-disk.lua"
download: /assets/slurm-lua/epilog-drain-on-full-disk.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua drain the node if local disk is full after a job", "slurm epilog programs", "epilog drain on full disk"]
related:
  - { slug: epilog-restore-cpu-governor, title: "Return the CPU governor to powersave after a job" }
  - { slug: epilog-remove-job-scratch, title: "Remove the per-job scratch directory in the Epilog" }
  - { slug: epilog-kill-user-processes, title: "Kill leftover processes when a user's last job ends" }
  - { slug: epilog-clean-tmp, title: "Remove a user's files from /tmp after their last job" }
  - { slug: warn-output-on-node-local-disk, title: "Warn when job output goes to node-local disk" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-drain-on-full-disk.lua](/assets/slurm-lua/epilog-drain-on-full-disk.lua){: .download-link} 50 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-drain-on-full-disk.lua
  Drain the node if local disk is full after a job

  Check local scratch after each job and drain the node when it is nearly
  full, so the next job is not started on a node that cannot write temporary
  files.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-drain-on-full-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATH = "/tmp"
local MAX_USED_PERCENT = 95

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local used = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", PATH)))
if used ~= nil and used >= MAX_USED_PERCENT then
  drain(string.format("epilog: %s is %d%% full after job %s", PATH, used, env("SLURM_JOB_ID", "?")))
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `PATH` | `"/tmp"` |  |
| `MAX_USED_PERCENT` | `95` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-drain-on-full-disk.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `df -P /tmp` prints "99" | exit 0; runs `/tmp is 99% full after job 4242` |
| `df -P /tmp` prints "12" | exit 0; does not run `scontrol` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Exits 0 after draining: the drain reason says what is wrong, and a second automatic drain from a failed Epilog would overwrite it.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
