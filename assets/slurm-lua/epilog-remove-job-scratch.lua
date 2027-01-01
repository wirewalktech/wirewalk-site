#!/usr/bin/env lua
--[[
  epilog-remove-job-scratch.lua
  Remove the per-job scratch directory in the Epilog

  Delete the job's private directory on node-local scratch when the job
  ends. The counterpart of the Prolog that creates it.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-remove-job-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH_ROOT = "/local/scratch"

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

local job = env("SLURM_JOB_ID")
if not safe_id(job) then os.exit(0) end
run(string.format("rm -rf --one-file-system %s/%s", SCRATCH_ROOT, job))
os.exit(0)
