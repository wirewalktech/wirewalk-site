#!/usr/bin/env lua
--[[
  epilogslurmctld-remove-shared-scratch.lua
  Remove the per-job shared scratch directory

  Delete the job's directory on shared scratch from the controller once the
  job has ended. Runs once per job no matter how many nodes it used.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-remove-shared-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/scratch/jobs"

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

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local job, user = env("SLURM_JOB_ID"), env("SLURM_JOB_USER")
if not (safe_id(job) and safe_id(user)) then os.exit(0) end
run(string.format("rm -rf --one-file-system %s/%s/%s &", ROOT, user, job))
os.exit(0)
