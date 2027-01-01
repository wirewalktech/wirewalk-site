#!/usr/bin/env lua
--[[
  unkillablestepprogram-collect-evidence.lua
  UnkillableStepProgram: capture why a step would not die

  When slurmd gives up killing a step, save the process table and stack
  state of the stuck processes to a file before the node is drained.
  Otherwise the evidence is gone at reboot.

  Standalone Lua program for Slurm UnkillableStepProgram.
  It runs as root on a node when a step cannot be killed within UnkillableStepTimeout.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/unkillablestepprogram-collect-evidence/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "unkillablestepprogram-collect-evidence"  -- syslog tag
local DIRECTORY = "/var/log/slurm/unkillable"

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

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local job = env("SLURM_JOB_ID", "unknown")
if not safe_id(job) then job = "unknown" end
local path = string.format("%s/unkillable-%s-%d.txt", DIRECTORY, job, os.time())
run("mkdir -p " .. DIRECTORY)
run(string.format("(date; ps -eo pid,ppid,stat,wchan:32,etime,user,args; echo; dmesg | tail -n 100) > %s 2>&1", path))
log("unkillable step for job %s; evidence in %s", job, path)
os.exit(0)
