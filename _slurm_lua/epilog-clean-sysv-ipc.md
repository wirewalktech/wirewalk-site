---
layout: script
title: "Remove leftover SysV IPC objects after a job"
seo_title: "Remove leftover SysV IPC objects after a job (Slurm Epilog)"
description: "Delete System V shared memory segments and semaphores still owned by the user after their last job on the node."
summary: "Delete System V shared memory segments and semaphores still owned by the user after their last job on the node. Old MPI and commercial codes leak them and eventually exhaust kernel limits."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-clean-sysv-ipc.lua"
download: /assets/slurm-lua/epilog-clean-sysv-ipc.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua remove leftover sysv ipc objects after a job", "slurm epilog programs", "epilog clean sysv ipc"]
related:
  - { slug: epilog-drop-caches, title: "Drop the page cache after each exclusive job" }
  - { slug: epilog-gpu-leftover-check, title: "Find GPU processes left behind after a job" }
  - { slug: epilog-log-oom-kills, title: "Record kernel OOM kills that happened during a job" }
  - { slug: epilog-log-job-end, title: "Log job ends on the compute node" }
  - { slug: taskepilog-clean-task-files, title: "Remove per-task temporary files after each task" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-clean-sysv-ipc.lua](/assets/slurm-lua/epilog-clean-sysv-ipc.lua){: .download-link} 60 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-clean-sysv-ipc.lua
  Remove leftover SysV IPC objects after a job

  Delete System V shared memory segments and semaphores still owned by the
  user after their last job on the node. Old MPI and commercial codes leak
  them and eventually exhaust kernel limits.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-clean-sysv-ipc/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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

local user, job = env("SLURM_JOB_USER"), env("SLURM_JOB_ID", "")
local node = env("SLURMD_NODENAME") or sh("hostname -s")
if not safe_id(user) or user == "root" then os.exit(0) end
for other in sh(string.format("squeue -h -o %%A -u %s -w %s", user, node)):gmatch("%d+") do
  if other ~= job then os.exit(0) end
end
for kind, flag in pairs({ ["-m"] = "-m", ["-s"] = "-s" }) do
  for line in sh("ipcs " .. kind):gmatch("[^\n]+") do
    local id, owner = line:match("^%S+%s+(%d+)%s+(%S+)")
    if id and owner == user then run(string.format("ipcrm %s %s", flag, id)) end
  end
end
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-clean-sysv-ipc.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h` prints "4242"; `ipcs -m` prints "key shmid owner perms bytes\n0x0 98304 alic…"; `ipcs -s` prints nothing | exit 0; runs `ipcrm -m 98304`; does not run `ipcrm -m 98305` |
| `squeue -h` prints "4242\n7" | exit 0; does not run `ipcrm` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- An Epilog that exits non-zero drains the node. Keep clean-up steps tolerant of things that are already gone.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
