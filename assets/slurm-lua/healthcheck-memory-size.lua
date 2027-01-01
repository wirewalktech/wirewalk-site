#!/usr/bin/env lua
--[[
  healthcheck-memory-size.lua
  Health check: installed memory matches expectation

  Drain the node when MemTotal is below what the node should have. A failed
  DIMM usually shows up as a machine that boots happily with less memory.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-memory-size/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXPECTED_GB = 256
local TOLERANCE = 0.95 -- kernel reserves a little; drain below this share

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

local total_kb = tonumber((read_file("/proc/meminfo") or ""):match("MemTotal:%s+(%d+)"))
if total_kb == nil then os.exit(0) end
local total_gb = total_kb / 1024 / 1024
if total_gb < EXPECTED_GB * TOLERANCE then
  drain(string.format("health: %d GB memory, expected %d GB (DIMM failure?)", math.floor(total_gb), EXPECTED_GB))
  os.exit(1)
end
os.exit(0)
