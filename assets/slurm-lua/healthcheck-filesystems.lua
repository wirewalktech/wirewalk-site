#!/usr/bin/env lua
--[[
  healthcheck-filesystems.lua
  Health check: required filesystems are mounted

  Drain the node when a required filesystem is missing from /proc/mounts or
  is mounted read-only when it should be writable.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-filesystems/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local REQUIRED = { ["/home"] = true, ["/scratch"] = true, ["/apps"] = false } -- path -> must be writable

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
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
for path, want_rw in pairs(REQUIRED) do
  local options = mounts:match("%S+ " .. path:gsub("%p", "%%%0") .. " %S+ (%S+)")
  if options == nil then
    drain("health: " .. path .. " not mounted")
    os.exit(1)
  elseif want_rw and ("," .. options .. ","):find(",ro,", 1, true) then
    drain("health: " .. path .. " is read-only")
    os.exit(1)
  end
end
os.exit(0)
