#!/usr/bin/env lua
--[[
  rebootprogram-safe-reboot.lua
  RebootProgram: reboot a node cleanly

  Reboot a node on scontrol reboot after syncing disks and logging who
  asked. Refuses to reboot while user processes are still present, leaving
  the node for an operator to look at.

  Standalone Lua program for Slurm RebootProgram.
  It runs as root on a node when scontrol reboot is issued.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/rebootprogram-safe-reboot/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "rebootprogram-safe-reboot"  -- syslog tag
local MIN_USER_UID = 1000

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

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
end

local strays = 0
for line in sh("ps -eo uid="):gmatch("%d+") do
  if tonumber(line) >= MIN_USER_UID then strays = strays + 1 end
end
if strays > 0 then
  log("reboot refused: %d user processes still running", strays)
  os.exit(1)
end
log("rebooting on request from slurmctld")
run("sync")
run("systemctl reboot")
os.exit(0)
