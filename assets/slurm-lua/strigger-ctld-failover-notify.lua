#!/usr/bin/env lua
--[[
  strigger-ctld-failover-notify.lua
  strigger program: alert on controller failover

  A trigger program that sends an alert when the backup controller takes
  over, or the primary resumes. Failovers are quiet by design, and people
  should still hear about them.

  Standalone Lua program for Slurm strigger program.
  It is registered with strigger and runs as the trigger owner on the controller.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strigger-ctld-failover-notify/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ADMIN_ADDRESS = "hpc-ops@example.org"

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local what = arg[1] or "controller event"
local host = sh("hostname -s")
local text = string.format("Slurm controller event on %s at %s: %s", host, os.date("%Y-%m-%d %H:%M:%S"), what:gsub("[^%w%s_%-]", ""))
os.execute(string.format("logger -p daemon.crit -t slurm-trigger '%s'", text))
local mail = io.popen(string.format("/bin/mail -s '%s' %s", text, ADMIN_ADDRESS), "w")
if mail ~= nil then
  mail:write(sh("scontrol ping"), "\n")
  mail:close()
end
os.exit(0)
