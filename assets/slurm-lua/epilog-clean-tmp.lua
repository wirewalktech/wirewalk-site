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
