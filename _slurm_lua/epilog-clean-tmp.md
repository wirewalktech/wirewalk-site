---
layout: script
title: "Remove a user's files from /tmp after their last job"
seo_title: "Remove a user's files from /tmp after their last job"
description: "Delete files owned by the job user from /tmp and /var/tmp once they have no other job on the node."
summary: "Delete files owned by the job user from /tmp and /var/tmp once they have no other job on the node. Keeps shared temporary directories from filling up over weeks."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-clean-tmp.lua"
download: /assets/slurm-lua/epilog-clean-tmp.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua remove a user's files from /tmp after their last job", "slurm epilog programs", "epilog clean tmp"]
related:
  - { slug: epilog-clean-dev-shm, title: "Clear a user's /dev/shm files after their last job" }
  - { slug: epilog-clean-sysv-ipc, title: "Remove leftover SysV IPC objects after a job" }
  - { slug: epilog-drop-caches, title: "Drop the page cache after each exclusive job" }
  - { slug: epilog-gpu-leftover-check, title: "Find GPU processes left behind after a job" }
  - { slug: taskepilog-clean-task-files, title: "Remove per-task temporary files after each task" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-clean-tmp.lua](/assets/slurm-lua/epilog-clean-tmp.lua){: .download-link} 61 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-clean-tmp.lua
  Remove a user's files from /tmp after their last job

  Delete files owned by the job user from /tmp and /var/tmp once they have
  no other job on the node. Keeps shared temporary directories from filling
  up over weeks.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-clean-tmp/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DIRECTORIES = { "/tmp", "/var/tmp" }
local MIN_USER_UID = 1000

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

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local user, uid, job = env("SLURM_JOB_USER"), env("SLURM_JOB_UID"), env("SLURM_JOB_ID", "")
local node = env("SLURMD_NODENAME") or sh("hostname -s")
if not (safe_id(user) and safe_id(uid)) or (tonumber(uid) or 0) < MIN_USER_UID then os.exit(0) end
for other in sh(string.format("squeue -h -o %%A -u %s -w %s", user, node)):gmatch("%d+") do
  if other ~= job then os.exit(0) end
end
for _, dir in ipairs(DIRECTORIES) do
  run(string.format("find %s -xdev -mindepth 1 -user %s -delete", dir, uid))
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DIRECTORIES` | `{ "/tmp", "/var/tmp" }` |  |
| `MIN_USER_UID` | `1000` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-clean-tmp.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h` prints "4242" | exit 0; runs `find /tmp -xdev -mindepth 1 -user 1000 -delete`; runs `find /var/tmp -xdev` |
| `squeue -h` prints "4242\n5000" | exit 0; does not run `find` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- An Epilog that exits non-zero drains the node. Keep clean-up steps tolerant of things that are already gone.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
