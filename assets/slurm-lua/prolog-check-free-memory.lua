#!/usr/bin/env lua
--[[
  prolog-check-free-memory.lua
  Check available memory before each job

  Compare MemAvailable with a floor before starting a job. Catches nodes
  where a leaked tmpfs or runaway daemon has eaten the memory Slurm believes
  is free.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-check-free-memory/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-check-free-memory"  -- syslog tag
local MIN_FRACTION = 0.8 -- an idle node should have at least this share of memory available

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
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

local meminfo = read_file("/proc/meminfo") or ""
local total = tonumber(meminfo:match("MemTotal:%s+(%d+)")) or 0
local avail = tonumber(meminfo:match("MemAvailable:%s+(%d+)")) or 0
if env("SLURM_JOB_EXCLUSIVE") ~= nil and total > 0 and avail / total < MIN_FRACTION then
  log("only %d%% of memory available before exclusive job", math.floor(100 * avail / total))
  drain(string.format("prolog: %d%% memory available on idle node", math.floor(100 * avail / total)))
  os.exit(1)
end
os.exit(0)
