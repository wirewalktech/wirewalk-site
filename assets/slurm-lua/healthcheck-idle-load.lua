#!/usr/bin/env lua
--[[
  healthcheck-idle-load.lua
  Health check: high load on a node with no jobs

  Drain a node that shows a high load average while Slurm has no job running
  on it. Something is consuming the node outside the scheduler: a stuck
  process, a user's ssh session, a runaway daemon.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-idle-load/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_IDLE_LOAD = 4.0 -- five-minute load average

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

local load = tonumber((read_file("/proc/loadavg") or ""):match("^%S+ (%S+)")) or 0
if load < MAX_IDLE_LOAD then os.exit(0) end
local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
if sh("squeue -h -o %A -w " .. node .. " -t running") == "" then
  drain(string.format("health: load %.1f with no jobs running", load))
  os.exit(1)
end
os.exit(0)
