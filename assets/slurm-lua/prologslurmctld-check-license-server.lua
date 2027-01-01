#!/usr/bin/env lua
--[[
  prologslurmctld-check-license-server.lua
  Check the license server before starting licensed jobs

  For jobs that hold a Slurm license, confirm the real license server
  answers before the job starts. If it does not, the job is requeued and
  held instead of crashing at launch.

  Standalone Lua program for Slurm PrologSlurmctld.
  It runs as SlurmUser on the controller before the job starts.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prologslurmctld-check-license-server/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local CHECKS = {                                   -- license name -> command that exits 0 when the server is healthy
  matlab = "/apps/flexlm/lmstat -c 27000@lic1 -a",
}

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

local licenses = env("SLURM_JOB_LICENSES", "")
for name, check in pairs(CHECKS) do
  if licenses:find(name, 1, true) and not run(check .. " >/dev/null 2>&1") then
    run(string.format("logger -t prologslurmctld 'license server check failed for %s, job %s requeued'", name, env("SLURM_JOB_ID", "?")))
    os.exit(1)
  end
end
os.exit(0)
