#!/usr/bin/env lua
--[[
  healthcheck-gpu-errors.lua
  Health check: GPU ECC and retired pages

  Drain the node when a GPU reports uncorrected ECC errors or has pages
  pending retirement, both signs that the card needs a reset or replacement
  before it corrupts a job.

  Standalone Lua program for Slurm HealthCheckProgram.
  It runs as root on every node at HealthCheckInterval.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/healthcheck-gpu-errors/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_UNCORRECTED = 0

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

local out = sh("nvidia-smi --query-gpu=index,ecc.errors.uncorrected.aggregate.total,retired_pages.pending --format=csv,noheader,nounits")
for line in out:gmatch("[^\n]+") do
  local index, ecc, pending = line:match("^(%d+),%s*([^,]+),%s*(%S+)")
  if index and ((tonumber(ecc) or 0) > MAX_UNCORRECTED or pending == "Yes") then
    drain(string.format("health: GPU %s uncorrected_ecc=%s retire_pending=%s", index, ecc, pending))
    os.exit(1)
  end
end
os.exit(0)
