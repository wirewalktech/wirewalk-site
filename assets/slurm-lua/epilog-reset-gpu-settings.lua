#!/usr/bin/env lua
--[[
  epilog-reset-gpu-settings.lua
  Reset GPU compute mode and power limits after a job

  Return the job's GPUs to default compute mode and clear any application
  clock settings when the job ends, undoing what a Prolog or the user
  changed.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-reset-gpu-settings/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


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

local gpus = env("SLURM_JOB_GPUS")
if gpus == nil then os.exit(0) end
for index in gpus:gmatch("%d+") do
  run(string.format("nvidia-smi -i %s -c DEFAULT >/dev/null", index))
  run(string.format("nvidia-smi -i %s -rac >/dev/null", index))
end
os.exit(0)
