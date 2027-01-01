---
layout: script
title: "Verify required filesystems before each job"
seo_title: "Verify required filesystems before each job (Slurm Prolog)"
description: "Check that the shared filesystems a job needs are mounted on the node before it starts. A node that lost its scratch mount otherwise fails every job sent..."
summary: "Check that the shared filesystems a job needs are mounted on the node before it starts. A node that lost its scratch mount otherwise fails every job sent to it within seconds."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: prolog
category_title: "Prolog programs"
kind_label: "Slurm Prolog in Lua"
code_language: lua
filename: "prolog-check-mounts.lua"
download: /assets/slurm-lua/prolog-check-mounts.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm prolog lua verify required filesystems before each job", "slurm prolog programs", "prolog check mounts"]
related:
  - { slug: prolog-drop-caches, title: "Drop the page cache before each job" }
  - { slug: prolog-check-free-memory, title: "Check available memory before each job" }
  - { slug: prolog-check-foreign-processes, title: "Refuse to start on nodes with stray user processes" }
  - { slug: prolog-set-cpu-governor, title: "Set the CPU governor to performance for each job" }
  - { slug: healthcheck-filesystems, title: "Health check: required filesystems are mounted" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node before the job's first step. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download prolog-check-mounts.lua](/assets/slurm-lua/prolog-check-mounts.lua){: .download-link} 63 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  prolog-check-mounts.lua
  Verify required filesystems before each job

  Check that the shared filesystems a job needs are mounted on the node
  before it starts. A node that lost its scratch mount otherwise fails every
  job sent to it within seconds.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-mounts/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-check-mounts"  -- syslog tag
local REQUIRED = { "/home", "/scratch", "/apps" } -- mount points every job needs

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
end

-- Whole file as a string, or nil when it cannot be read.
local function read_file(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local data = fh:read("*a")
  fh:close()
  return data
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local mounts = read_file("/proc/mounts") or ""
for _, path in ipairs(REQUIRED) do
  if not mounts:find(" " .. path .. " ", 1, true) then
    log("%s is not mounted", path)
    drain("prolog: " .. path .. " not mounted")
    os.exit(1)
  end
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `REQUIRED` | `{ "/home", "/scratch", "/apps" }` | mount points every job needs |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Prolog=/etc/slurm/prolog.d/prolog-check-mounts.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| /proc/mounts contains "nfs:/home /home nfs rw 0 0\nlustre /scratch…" | exit 0 |
| /proc/mounts contains "nfs:/home /home nfs rw 0 0\nnfs:/apps /apps…" | exit 1; runs `Reason='prolog: /scratch not mounted'` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A Prolog that exits non-zero drains the node and requeues the job. Make sure every failure path is one you want to take the node out for.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
