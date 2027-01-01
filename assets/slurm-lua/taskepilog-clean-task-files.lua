#!/usr/bin/env lua
--[[
  taskepilog-clean-task-files.lua
  Remove per-task temporary files after each task

  Delete temporary files a task created under a per-task name in the job's
  scratch directory when the task ends, so long multi-step jobs do not
  accumulate them.

  Standalone Lua program for Slurm TaskEpilog.
  It runs as the job user after every task.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskepilog-clean-task-files/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH_ROOT = "/local/scratch" -- only paths under this are ever removed

local tmp, job, task = os.getenv("TMPDIR"), os.getenv("SLURM_JOB_ID"), os.getenv("SLURM_PROCID")
if tmp == nil or job == nil or task == nil or not task:match("^%d+$") then return end
if tmp:sub(1, #SCRATCH_ROOT + 1) ~= SCRATCH_ROOT .. "/" or tmp:find("..", 1, true) or tmp:find("'", 1, true) then return end
os.execute(string.format("rm -rf -- '%s/task.%s'", tmp, task))
