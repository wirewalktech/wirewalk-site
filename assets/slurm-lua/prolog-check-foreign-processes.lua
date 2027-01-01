#!/usr/bin/env lua
--[[
  prolog-check-foreign-processes.lua
  Refuse to start on nodes with stray user processes

  Before an exclusive job starts, look for processes owned by ordinary users
  other than the job owner. Leftovers from a crashed job would steal cores
  and distort results.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-foreign-processes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-check-foreign-processes"  -- syslog tag
local MIN_USER_UID = 1000 -- uids below this are system accounts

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

if env("SLURM_JOB_EXCLUSIVE") == nil then os.exit(0) end
local owner = env("SLURM_JOB_UID", "")
local strays = {}
for line in sh("ps -eo uid=,pid=,comm="):gmatch("[^\n]+") do
  local uid, pid, comm = line:match("^%s*(%d+)%s+(%d+)%s+(%S+)")
  if uid and tonumber(uid) >= MIN_USER_UID and uid ~= owner then
    strays[#strays + 1] = pid .. ":" .. comm
  end
end
if #strays > 0 then
  log("stray processes before job %s: %s", env("SLURM_JOB_ID", "?"), table.concat(strays, " "))
  drain("prolog: stray user processes (" .. #strays .. ")")
  os.exit(1)
end
os.exit(0)
