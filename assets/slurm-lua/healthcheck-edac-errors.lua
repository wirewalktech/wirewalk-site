#!/usr/bin/env lua
--[[
  healthcheck-edac-errors.lua
  Health check: uncorrectable memory errors

  Drain the node when the kernel's EDAC counters show uncorrectable memory
  errors, or correctable errors above a threshold that usually precedes a
  DIMM failure.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-edac-errors/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_CORRECTABLE = 1000 -- since boot
local MAX_CONTROLLERS = 8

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

local ue, ce = 0, 0
for controller = 0, MAX_CONTROLLERS - 1 do
  ue = ue + (tonumber(read_file(string.format("/sys/devices/system/edac/mc/mc%d/ue_count", controller)) or "") or 0)
  ce = ce + (tonumber(read_file(string.format("/sys/devices/system/edac/mc/mc%d/ce_count", controller)) or "") or 0)
end
if ue > 0 or ce > MAX_CORRECTABLE then
  drain(string.format("health: memory errors uncorrectable=%d correctable=%d", ue, ce))
  os.exit(1)
end
os.exit(0)
