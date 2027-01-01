#!/usr/bin/env lua
--[[
  healthcheck-gpu-count.lua
  Health check: all GPUs are visible

  Drain the node when nvidia-smi sees fewer GPUs than the node has. A GPU
  that has fallen off the bus leaves Slurm handing out a device that no
  longer exists.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-gpu-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXPECTED_GPUS = 4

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

local seen = 0
for _ in sh("nvidia-smi --query-gpu=index --format=csv,noheader"):gmatch("%d+") do seen = seen + 1 end
if seen < EXPECTED_GPUS then
  drain(string.format("health: %d of %d GPUs visible", seen, EXPECTED_GPUS))
  os.exit(1)
end
os.exit(0)
