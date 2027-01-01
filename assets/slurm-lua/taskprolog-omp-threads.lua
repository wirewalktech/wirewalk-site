#!/usr/bin/env lua
--[[
  taskprolog-omp-threads.lua
  Export OMP_NUM_THREADS from the task's CPU count

  Set OMP_NUM_THREADS to the CPUs allocated to each task when the user has
  not set it, so threaded programs match their allocation by default.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-omp-threads/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


if os.getenv("OMP_NUM_THREADS") == nil then
  local cpus = tonumber(os.getenv("SLURM_CPUS_PER_TASK") or "") or 1
  print(string.format("export OMP_NUM_THREADS=%d", cpus))
end
