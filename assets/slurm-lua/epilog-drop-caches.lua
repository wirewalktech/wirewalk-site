#!/usr/bin/env lua
--[[
  epilog-drop-caches.lua
  Drop the page cache after each exclusive job

  Flush the page cache after a whole-node job ends, so the next job starts
  with memory and NUMA balance in a known state.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-drop-caches/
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

if env("SLURM_JOB_EXCLUSIVE") == nil then os.exit(0) end
run("sync")
local fh = io.open("/proc/sys/vm/drop_caches", "w")
if fh ~= nil then
  fh:write("3\n")
  fh:close()
end
os.exit(0)
