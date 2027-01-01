#!/usr/bin/env lua
--[[
  taskprolog-print-binding.lua
  Show each task's CPU binding in the job output

  Print the CPU list each task is bound to at the top of the output when a
  debug variable is set. The quickest way to answer whether binding is doing
  what the user thinks.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-print-binding/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SWITCH = "SHOW_BINDING" -- users opt in with: export SHOW_BINDING=1

if os.getenv(SWITCH) ~= "1" then return end
local fh = io.open("/proc/self/status", "r")
if fh == nil then return end
for line in fh:lines() do
  local cpus = line:match("^Cpus_allowed_list:%s*(%S+)")
  if cpus then
    print(string.format("print task %s on %s bound to CPUs %s", os.getenv("SLURM_PROCID") or "?", os.getenv("SLURMD_NODENAME") or "?", cpus))
  end
end
fh:close()
