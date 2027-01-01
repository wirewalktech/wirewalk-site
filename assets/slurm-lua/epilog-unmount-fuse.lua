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
