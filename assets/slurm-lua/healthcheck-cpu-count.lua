#!/usr/bin/env lua
--[[
  healthcheck-cpu-count.lua
  Health check: all CPUs are online

  Drain the node when the number of online CPUs is lower than expected.
  Catches cores taken offline by hardware errors and nodes that booted with
  the wrong SMT setting.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-cpu-count/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXPECTED_CPUS = 128 -- logical CPUs, as in the node's slurm.conf definition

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

local online = tonumber(sh("getconf _NPROCESSORS_ONLN"))
if online ~= nil and online ~= EXPECTED_CPUS then
  drain(string.format("health: %d CPUs online, expected %d", online, EXPECTED_CPUS))
  os.exit(1)
end
os.exit(0)
