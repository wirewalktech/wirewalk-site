#!/usr/bin/env lua
--[[
  epilog-log-job-end.lua
  Log job ends on the compute node

  Write a syslog line on the node when a job ends there. Together with the
  matching Prolog it brackets the job in the node's own log.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-log-job-end/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "epilog-log-job-end"  -- syslog tag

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

log("job_end job=%s user=%s node=%s", env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"), env("SLURMD_NODENAME", "?"))
os.exit(0)
