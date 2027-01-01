#!/usr/bin/env lua
--[[
  prolog-drop-caches.lua
  Drop the page cache before each job

  Flush the page cache, dentries and inodes before a job starts on a
  whole-node allocation, so timings do not depend on what the previous job
  left in memory.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-drop-caches/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ONLY_EXCLUSIVE = true -- skip nodes that other jobs are sharing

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

if env("SLURM_JOB_EXCLUSIVE") == nil and ONLY_EXCLUSIVE then os.exit(0) end
run("sync")
local fh = io.open("/proc/sys/vm/drop_caches", "w")
if fh ~= nil then
  fh:write("3\n")
  fh:close()
end
os.exit(0)
