#!/usr/bin/env lua
--[[
  healthcheck-temperature.lua
  Health check: CPU temperature

  Drain the node when any thermal zone reports a temperature above a
  threshold, before thermal throttling silently halves the node's
  performance or the BMC powers it off.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-temperature/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CELSIUS = 90
local MAX_ZONES = 16 -- thermal zones to scan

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

local hottest = 0
for zone = 0, MAX_ZONES - 1 do
  local raw = tonumber(read_file(string.format("/sys/class/thermal/thermal_zone%d/temp", zone)) or "")
  if raw and raw / 1000 > hottest then hottest = raw / 1000 end
end
if hottest > MAX_CELSIUS then
  drain(string.format("health: temperature %d C", math.floor(hottest)))
  os.exit(1)
end
os.exit(0)
