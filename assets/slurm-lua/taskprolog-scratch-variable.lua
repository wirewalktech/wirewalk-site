#!/usr/bin/env lua
--[[
  taskprolog-scratch-variable.lua
  Export a SCRATCH variable for each job

  Export SCRATCH and JOB_SCRATCH pointing at the user's shared scratch space
  and a per-job subdirectory, so scripts can be written without hard-coded
  paths.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-scratch-variable/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ROOT = "/scratch"

local user, job = os.getenv("USER") or os.getenv("SLURM_JOB_USER"), os.getenv("SLURM_JOB_ID")
if user == nil or job == nil or not user:match("^[%w_%.%-]+$") or not job:match("^%d+$") then return end
print(string.format("export SCRATCH=%s/%s", ROOT, user))
print(string.format("export JOB_SCRATCH=%s/%s/%s", ROOT, user, job))
