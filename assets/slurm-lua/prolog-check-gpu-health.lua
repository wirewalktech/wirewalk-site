#!/usr/bin/env lua
--[[
  prolog-check-gpu-health.lua
  Check GPU health before each job

  Query nvidia-smi before a GPU job starts and drain the node if a GPU has
  fallen off the bus or reports uncorrected ECC errors, so the job is
  requeued elsewhere instead of failing.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-gpu-health/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_UNCORRECTED = 0 -- uncorrected ECC errors tolerated since driver load

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

if env("SLURM_JOB_GPUS") == nil and env("CUDA_VISIBLE_DEVICES") == nil then os.exit(0) end
local out = sh("nvidia-smi --query-gpu=index,ecc.errors.uncorrected.volatile.total --format=csv,noheader,nounits")
if out == "" then
  drain("prolog: nvidia-smi returned nothing (driver or GPU failure)")
  os.exit(1)
end
for line in out:gmatch("[^\n]+") do
  local index, errors = line:match("^(%d+),%s*(%S+)")
  if index == nil or line:lower():find("lost", 1, true) or line:lower():find("error", 1, true) then
    drain("prolog: GPU fault: " .. line)
    os.exit(1)
  end
  if tonumber(errors) and tonumber(errors) > MAX_UNCORRECTED then
    drain(string.format("prolog: GPU %s has %s uncorrected ECC errors", index, errors))
    os.exit(1)
  end
end
os.exit(0)
