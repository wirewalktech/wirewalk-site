#!/usr/bin/env lua
--[[
  completing-jobs-report.lua
  Find jobs stuck in the completing state

  List jobs that have been in CG (completing) state longer than a few
  minutes, with their nodes. A stuck epilog or an unreachable node is nearly
  always behind them.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/completing-jobs-report/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_MINUTES = 10

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, found = os.time(), 0
for line in sh("squeue -h -t CG -o '%i|%u|%e|%N'"):gmatch("[^\n]+") do
  local id, user, stamp, nodes = line:match("^([^|]*)|([^|]*)|([^|]*)|(.*)$")
  local y, mo, d, h, mi, s = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+):(%d+)")
  if y then
    local minutes = (now - os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi), sec = tonumber(s) })) / 60
    if minutes >= MIN_MINUTES then
      print(string.format("job %s (%s) completing for %d min on %s", id, user, math.floor(minutes), nodes))
      found = found + 1
    end
  end
end
os.exit(found > 0 and 1 or 0)
