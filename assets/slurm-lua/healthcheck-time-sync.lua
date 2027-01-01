#!/usr/bin/env lua
--[[
  healthcheck-time-sync.lua
  Health check: clock is synchronized

  Drain the node when chrony reports the clock unsynchronized or off by more
  than a threshold. Munge rejects credentials from nodes whose clocks have
  drifted.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-time-sync/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_OFFSET_SECONDS = 0.5

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local tracking = sh("chronyc -n tracking")
if tracking == "" then
  drain("health: chronyd not answering")
  os.exit(1)
end
local offset = tonumber(tracking:match("System time%s*:%s*([%d%.]+) seconds")) or 0
if offset > MAX_OFFSET_SECONDS or tracking:find("Not synchronised", 1, true) then
  drain(string.format("health: clock offset %.3f s", offset))
  os.exit(1)
end
os.exit(0)
