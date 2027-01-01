#!/usr/bin/env lua
--[[
  taskprolog-set-tmpdir.lua
  Point TMPDIR at the job's scratch directory

  Export TMPDIR for every task so temporary files go to the job's private
  scratch directory instead of the shared /tmp. Works with a Prolog that
  creates the directory.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-set-tmpdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH_ROOT = "/local/scratch"

local job = os.getenv("SLURM_JOB_ID")
if job ~= nil and job:match("^%d+$") then
  print(string.format("export TMPDIR=%s/%s", SCRATCH_ROOT, job))
end
