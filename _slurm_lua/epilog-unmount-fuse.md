---
layout: script
title: "Unmount FUSE filesystems a job left behind"
seo_title: "Unmount FUSE filesystems a job left behind (Slurm Epilog)"
description: "Lazily unmount FUSE mounts owned by the job user, such as sshfs or container overlays, when their last job on the node ends."
summary: "Lazily unmount FUSE mounts owned by the job user, such as sshfs or container overlays, when their last job on the node ends. Stale FUSE mounts hang anything that walks the directory tree."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: epilog
category_title: "Epilog programs"
kind_label: "Slurm Epilog in Lua"
code_language: lua
filename: "epilog-unmount-fuse.lua"
download: /assets/slurm-lua/epilog-unmount-fuse.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilog lua unmount fuse filesystems a job left behind", "slurm epilog programs", "epilog unmount fuse"]
related:
  - { slug: epilog-drain-on-full-disk, title: "Drain the node if local disk is full after a job" }
  - { slug: epilog-restore-cpu-governor, title: "Return the CPU governor to powersave after a job" }
  - { slug: epilog-remove-job-scratch, title: "Remove the per-job scratch directory in the Epilog" }
  - { slug: epilog-kill-user-processes, title: "Kill leftover processes when a user's last job ends" }
  - { slug: block-output-prefixes, title: "Block job output on forbidden filesystems" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as root on each compute node after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilog-unmount-fuse.lua](/assets/slurm-lua/epilog-unmount-fuse.lua){: .download-link} 69 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilog-unmount-fuse.lua
  Unmount FUSE filesystems a job left behind

  Lazily unmount FUSE mounts owned by the job user, such as sshfs or
  container overlays, when their last job on the node ends. Stale FUSE
  mounts hang anything that walks the directory tree.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-unmount-fuse/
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

-- Whole file as a string, or nil when it cannot be read.
local function read_file(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local data = fh:read("*a")
  fh:close()
  return data
end

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local user, uid, job = env("SLURM_JOB_USER"), env("SLURM_JOB_UID"), env("SLURM_JOB_ID", "")
local node = env("SLURMD_NODENAME") or sh("hostname -s")
if not (safe_id(user) and safe_id(uid)) then os.exit(0) end
for other in sh(string.format("squeue -h -o %%A -u %s -w %s", user, node)):gmatch("%d+") do
  if other ~= job then os.exit(0) end
end
for line in (read_file("/proc/mounts") or ""):gmatch("[^\n]+") do
  local target, fstype, options = line:match("^%S+%s+(%S+)%s+(%S+)%s+(%S+)")
  if fstype and fstype:match("^fuse") and options:find("user_id=" .. uid .. ",", 1, true) and not target:find("'", 1, true) then
    run("umount -l '" .. target .. "'")
  end
end
os.exit(0)
```

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
Epilog=/etc/slurm/epilog.d/epilog-unmount-fuse.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h` prints "4242"; /proc/mounts contains "alice@h:/d /tmp/mnt fuse.sshfs rw,nosuid,us…" | exit 0; runs `umount -l '/tmp/mnt'`; does not run `gvfs` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- An Epilog that exits non-zero drains the node. Keep clean-up steps tolerant of things that are already gone.
- Needs a Lua interpreter (5.1 or later) installed on every compute node.

{% endraw %}
