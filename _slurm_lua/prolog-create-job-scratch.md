---
layout: script
title: "Create a per-job scratch directory in the Prolog"
seo_title: "Create a per-job scratch directory in the Prolog"
description: "Create a private scratch directory for the job on the node's local disk, owned by the job user, before the job starts."
summary: "Create a private scratch directory for the job on the node's local disk, owned by the job user, before the job starts. Pair it with a TaskProlog that points TMPDIR at it."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-create-job-scratch.lua"
download: /assets/slurm-lua/prolog-create-job-scratch.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua create a per-job scratch directory in the prolog", "slurm prolog programs", "prolog create job scratch"]
related:
  - { slug: prolog-check-gpu-health, title: "Check GPU health before each job" }
  - { slug: prolog-check-mounts, title: "Verify required filesystems before each job" }
  - { slug: prolog-drop-caches, title: "Drop the page cache before each job" }
  - { slug: prolog-check-free-memory, title: "Check available memory before each job" }
  - { slug: prologslurmctld-create-shared-scratch, title: "Create a per-job directory on shared scratch" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-create-job-scratch.lua](/assets/slurm-lua/prolog-create-job-scratch.lua){: .download-link} 78 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-create-job-scratch.lua
  Create a per-job scratch directory in the Prolog

  Create a private scratch directory for the job on the node's local disk,
  owned by the job user, before the job starts. Pair it with a TaskProlog
  that points TMPDIR at it.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-create-job-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-create-job-scratch"  -- syslog tag
local SCRATCH_ROOT = "/local/scratch" -- node-local filesystem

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

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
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

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local job, uid, gid = env("SLURM_JOB_ID"), env("SLURM_JOB_UID"), env("SLURM_JOB_GID", "")
if not (safe_id(job) and safe_id(uid)) then
  log("missing or malformed SLURM_JOB_ID/SLURM_JOB_UID")
  os.exit(1)
end
local dir = SCRATCH_ROOT .. "/" .. job
local owner = uid
if safe_id(gid) then owner = uid .. ":" .. gid end
if not (run("mkdir -p -m 0700 " .. dir) and run("chown " .. owner .. " " .. dir)) then
  log("could not create %s", dir)
  drain("prolog: cannot create job scratch in " .. SCRATCH_ROOT)
  os.exit(1)
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SCRATCH_ROOT` | `"/local/scratch"` | node-local filesystem |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-create-job-scratch.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| a normal job environment | exit 0; runs `mkdir -p -m 0700 /local/scratch/4242`; runs `chown 1000:1000 /local/scratch/4242` |
| a normal job environment; `mkdir` exits 1 | exit 1; runs `scontrol update NodeName=node017 State=DRAIN` |
| SLURM_JOB_ID=1; rm -rf / | exit 1; does not run `mkdir` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
