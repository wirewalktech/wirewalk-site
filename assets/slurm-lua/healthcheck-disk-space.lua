#!/usr/bin/env lua
--[[
  healthcheck-disk-space.lua
  Health check: local disk space and inodes

  Drain the node when any listed local filesystem is above its usage
  threshold, by space or by inodes. A full /var or /tmp breaks slurmd in
  ways that look like job failures.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-disk-space/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LIMITS = { ["/"] = 95, ["/var"] = 90, ["/tmp"] = 95 } -- path -> percent used that drains the node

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

for path, limit in pairs(LIMITS) do
  local space = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", path)))
  local inodes = tonumber(sh(string.format("df -Pi %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", path)))
  if (space and space >= limit) or (inodes and inodes >= limit) then
    drain(string.format("health: %s at %d%% space, %d%% inodes", path, space or 0, inodes or 0))
    os.exit(1)
  end
end
os.exit(0)
