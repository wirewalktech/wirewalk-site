#!/usr/bin/env lua
--[[
  epilogslurmctld-archive-job-script.lua
  Archive each batch script when the job ends

  Save the batch script of every finished job into a dated archive directory
  using scontrol write batch_script. Support staff can then read exactly
  what a user ran.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-archive-job-script/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ARCHIVE = "/var/spool/slurm/job_scripts"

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
local dir = ARCHIVE .. "/" .. os.date("%Y-%m-%d")
run("mkdir -p -m 0750 " .. dir)
run(string.format("scontrol write batch_script %s %s/%s.sh >/dev/null 2>&1", job, dir, job))
os.exit(0)
