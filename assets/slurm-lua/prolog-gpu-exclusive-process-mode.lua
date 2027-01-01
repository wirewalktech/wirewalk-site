#!/usr/bin/env lua
--[[
  prolog-gpu-exclusive-process-mode.lua
  Put a job's GPUs in exclusive-process mode

  Set the compute mode of the GPUs allocated to the job to
  EXCLUSIVE_PROCESS, so a second process cannot silently share a GPU and
  halve everyone's throughput.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-gpu-exclusive-process-mode/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-gpu-exclusive-process-mode"  -- syslog tag

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local gpus = env("SLURM_JOB_GPUS")
if gpus == nil then os.exit(0) end
for index in gpus:gmatch("%d+") do
  if not run(string.format("nvidia-smi -i %s -c EXCLUSIVE_PROCESS >/dev/null", index)) then
    log("could not set compute mode on GPU %s", index)
  end
end
os.exit(0)
