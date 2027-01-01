#!/usr/bin/env lua
--[[
  epilog-gpu-leftover-check.lua
  Find GPU processes left behind after a job

  After a GPU job ends, check that nothing is still running on its GPUs.
  Leftover processes are killed; if they will not die the node is drained
  before the next job inherits a busy GPU.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-gpu-leftover-check/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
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

local gpus = env("SLURM_JOB_GPUS")
if gpus == nil then os.exit(0) end
local query = "nvidia-smi --query-compute-apps=pid --format=csv,noheader -i " .. gpus
local pids = sh(query)
if pids == "" then os.exit(0) end
for pid in pids:gmatch("%d+") do run("kill -KILL " .. pid) end
run("sleep 2")
if sh(query):match("%d+") then
  drain("epilog: GPU processes survived job " .. env("SLURM_JOB_ID", "?"))
  os.exit(1)
end
os.exit(0)
