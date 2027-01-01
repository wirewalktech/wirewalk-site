#!/usr/bin/env lua
--[[
  healthcheck-swap-usage.lua
  Health check: swap usage

  Drain the node when swap usage is above a threshold. A compute node that
  is swapping runs every job on it many times slower than normal.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-swap-usage/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_FRACTION = 0.5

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

local meminfo = read_file("/proc/meminfo") or ""
local total = tonumber(meminfo:match("SwapTotal:%s+(%d+)")) or 0
local free = tonumber(meminfo:match("SwapFree:%s+(%d+)")) or 0
if total > 0 and (total - free) / total > MAX_FRACTION then
  drain(string.format("health: %d%% of swap in use", math.floor(100 * (total - free) / total)))
  os.exit(1)
end
os.exit(0)
