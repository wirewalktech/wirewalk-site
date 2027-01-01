#!/usr/bin/env lua
--[[
  prologslurmctld-log-start.lua
  Log every job start from the controller

  Append a line to a controller-side log each time a job is about to start,
  with its nodes, partition and account. One file to tail for a live view of
  what the cluster is launching.

  Standalone Lua program for Slurm PrologSlurmctld.
  It runs as SlurmUser on the controller before the job starts.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prologslurmctld-log-start/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/job_starts.log"

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local fh = io.open(LOG_FILE, "a")
if fh ~= nil then
  fh:write(string.format("%s START job=%s user=%s account=%s partition=%s nodes=%s name=%s\n", os.date("%Y-%m-%dT%H:%M:%S"),
                         env("SLURM_JOB_ID", "?"), env("SLURM_JOB_USER", "?"), env("SLURM_JOB_ACCOUNT", "?"),
                         env("SLURM_JOB_PARTITION", "?"), env("SLURM_JOB_NODELIST", "?"), env("SLURM_JOB_NAME", "?")))
  fh:close()
end
os.exit(0)
