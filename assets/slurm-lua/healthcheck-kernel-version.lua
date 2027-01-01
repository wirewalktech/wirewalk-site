#!/usr/bin/env lua
--[[
  healthcheck-kernel-version.lua
  Health check: node runs the expected kernel

  Drain nodes that are not running the expected kernel release, for example
  after a rolling update where a few nodes missed their reboot.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-kernel-version/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXPECTED_PATTERN = "^5%.14%.0%-570%." -- Lua pattern for the kernel release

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

local running = (read_file("/proc/sys/kernel/osrelease") or ""):gsub("%s+$", "")
if running ~= "" and not running:match(EXPECTED_PATTERN) then
  drain("health: kernel " .. running .. " is not the expected release")
  os.exit(1)
end
os.exit(0)
