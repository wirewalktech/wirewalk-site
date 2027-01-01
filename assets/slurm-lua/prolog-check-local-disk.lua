#!/usr/bin/env lua
--[[
  prolog-check-local-disk.lua
  Check local disk space before each job

  Make sure the node's local scratch filesystem has free space before a job
  starts, and drain the node if it is nearly full.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-local-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-check-local-disk"  -- syslog tag
local PATH = "/local/scratch"
local MAX_USED_PERCENT = 90

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local used = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", PATH)))
if used == nil then
  log("cannot read disk usage of %s", PATH)
  os.exit(0)
end
if used >= MAX_USED_PERCENT then
  drain(string.format("prolog: %s is %d%% full", PATH, used))
  os.exit(1)
end
os.exit(0)
