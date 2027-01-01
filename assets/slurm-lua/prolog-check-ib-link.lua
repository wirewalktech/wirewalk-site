#!/usr/bin/env lua
--[[
  prolog-check-ib-link.lua
  Check the InfiniBand link before each job

  Confirm the node's InfiniBand port is Active and at the expected rate
  before a job starts. A port that renegotiated to a lower speed makes every
  MPI job on the node mysteriously slow.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-ib-link/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PORT = "/sys/class/infiniband/mlx5_0/ports/1"
local MIN_RATE_GBPS = 100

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

local state = (read_file(PORT .. "/state") or ""):gsub("%s+$", "")
local rate = tonumber((read_file(PORT .. "/rate") or ""):match("^(%d+)"))
if state == "" then os.exit(0) end
if not state:find("ACTIVE", 1, true) then
  drain("prolog: InfiniBand port state " .. state)
  os.exit(1)
end
if rate ~= nil and rate < MIN_RATE_GBPS then
  drain(string.format("prolog: InfiniBand link at %d Gb/s, expected %d", rate, MIN_RATE_GBPS))
  os.exit(1)
end
os.exit(0)
