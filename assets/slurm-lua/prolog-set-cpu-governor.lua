#!/usr/bin/env lua
--[[
  prolog-set-cpu-governor.lua
  Set the CPU governor to performance for each job

  Switch the CPU frequency governor to performance when a job starts on a
  node, for clusters that let idle nodes drop to powersave. The matching
  Epilog switches it back.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-set-cpu-governor/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-set-cpu-governor"  -- syslog tag
local GOVERNOR = "performance"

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

if not run("cpupower frequency-set -g " .. GOVERNOR .. " >/dev/null") then
  log("cpupower failed to set governor %s", GOVERNOR)
end
os.exit(0)
