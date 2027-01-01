#!/usr/bin/env lua
--[[
  prologslurmctld-create-shared-scratch.lua
  Create a per-job directory on shared scratch

  Create a job directory on the shared scratch filesystem from the
  controller before the job starts, so a multi-node job sees the same path
  on every node from its first line.

  Standalone Lua program for Slurm PrologSlurmctld.
  It runs as SlurmUser on the controller before the job starts.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prologslurmctld-create-shared-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/scratch/jobs" -- per-user directories here must already exist and belong to the users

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
local dir = string.format("%s/%s/%s", ROOT, user, job)
if not run("mkdir -p -m 0700 " .. dir) then
  run(string.format("logger -t prologslurmctld 'cannot create %s'", dir))
  os.exit(1)
end
os.exit(0)
