#!/usr/bin/env lua
--[[
  taskprolog-job-banner.lua
  Print a job banner at the top of the output

  Print a short header into the job's output from the first task of the
  batch step: job id, nodes, CPUs and start time. Every log then records
  where and when it ran.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-job-banner/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


if os.getenv("SLURM_PROCID") ~= "0" or os.getenv("SLURM_STEP_ID") ~= nil and os.getenv("SLURM_STEP_ID") ~= "0" then return end
print(string.format("print ==== job %s on %s, %s task(s), started %s ====", os.getenv("SLURM_JOB_ID") or "?",
                    os.getenv("SLURM_JOB_NODELIST") or "?", os.getenv("SLURM_NTASKS") or "1", os.date("%Y-%m-%d %H:%M:%S")))
