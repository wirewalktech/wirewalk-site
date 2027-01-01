#!/usr/bin/env lua
--[[
  prolog-check-time-sync.lua
  Check clock synchronization before each job

  Verify with chronyc that the node's clock is synchronized before running a
  job. Clock skew breaks munge authentication, make-based builds and
  distributed training checkpoints.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-time-sync/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_OFFSET_SECONDS = 1.0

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
local offset = tonumber(tracking:match("System time%s*:%s*([%d%.]+) seconds"))
local leap = tracking:match("Leap status%s*:%s*([^\n]+)") or ""
if offset == nil then os.exit(0) end
if offset > MAX_OFFSET_SECONDS or leap:find("Not synchronised", 1, true) then
  drain(string.format("prolog: clock offset %.3f s, leap status %s", offset, leap))
  os.exit(1)
end
os.exit(0)
