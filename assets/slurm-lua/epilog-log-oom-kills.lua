#!/usr/bin/env lua
--[[
  epilog-log-oom-kills.lua
  Record kernel OOM kills that happened during a job

  Scan the kernel log for out-of-memory kills since the job started and
  write them to syslog with the job id, so support can tell a user exactly
  which process was killed.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-log-oom-kills/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "epilog-log-oom-kills"  -- syslog tag
local MAX_LINES = 5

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

local started = tonumber(env("SLURM_JOB_START_TIME", "")) or (os.time() - 86400)
local out = sh(string.format("journalctl -k --since @%d --no-pager -g 'Out of memory|oom-kill'", started))
local count = 0
for line in out:gmatch("[^\n]+") do
  if line:find("Out of memory", 1, true) then
    count = count + 1
    if count <= MAX_LINES then log("job=%s %s", env("SLURM_JOB_ID", "?"), line:gsub("[%c']", " ")) end
  end
end
os.exit(0)
