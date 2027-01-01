#!/usr/bin/env lua
--[[
  epilog-restore-cpu-governor.lua
  Return the CPU governor to powersave after a job

  Switch the CPU governor back to an energy-saving setting when the last job
  leaves the node. The counterpart of a Prolog that sets performance.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-restore-cpu-governor/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local IDLE_GOVERNOR = "powersave"

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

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

local node = env("SLURMD_NODENAME") or sh("hostname -s")
local job = env("SLURM_JOB_ID", "")
for other in sh(string.format("squeue -h -o %%A -w %s -t running", node)):gmatch("%d+") do
  if other ~= job then os.exit(0) end
end
run("cpupower frequency-set -g " .. IDLE_GOVERNOR .. " >/dev/null")
os.exit(0)
