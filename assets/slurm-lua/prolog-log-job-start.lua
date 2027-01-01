#!/usr/bin/env lua
--[[
  prolog-log-job-start.lua
  Log job starts on the compute node

  Write a syslog line on the node when a job starts there, with user, job id
  and allocated GPUs. Lines up node-side events such as OOM kills and
  hardware errors with the job that was running.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-log-job-start/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-log-job-start"  -- syslog tag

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

log("job_start job=%s user=%s uid=%s gpus=%s node=%s", env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"),
    env("SLURM_JOB_UID", "?"), env("SLURM_JOB_GPUS", "none"), env("SLURMD_NODENAME", "?"))
os.exit(0)
