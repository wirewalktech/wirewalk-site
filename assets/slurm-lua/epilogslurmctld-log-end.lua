#!/usr/bin/env lua
--[[
  epilogslurmctld-log-end.lua
  Log every job end from the controller

  Append a line per finished job to a controller-side log with its exit
  code. Completes the pair with the start log for a simple timeline of the
  cluster.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-log-end/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/job_ends.log"

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local fh = io.open(LOG_FILE, "a")
if fh ~= nil then
  fh:write(string.format("%s END job=%s user=%s partition=%s exit=%s nodes=%s\n", os.date("%Y-%m-%dT%H:%M:%S"), env("SLURM_JOB_ID", "?"),
                         env("SLURM_JOB_USER", "?"), env("SLURM_JOB_PARTITION", "?"), env("SLURM_JOB_EXIT_CODE2", "?"), env("SLURM_JOB_NODELIST", "?")))
  fh:close()
end
os.exit(0)
