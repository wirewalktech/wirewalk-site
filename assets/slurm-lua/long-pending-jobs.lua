#!/usr/bin/env lua
--[[
  long-pending-jobs.lua
  Find jobs that have been pending for a long time

  List jobs that have waited longer than a threshold, with their reason. Old
  pending jobs are usually asking for something that can never be satisfied
  and nobody has told the user.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/long-pending-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_DAYS = 7

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, found = os.time(), 0
for line in sh("squeue -h -t PD -o '%i|%u|%V|%r|%P'"):gmatch("[^\n]+") do
  local id, user, stamp, reason, part = line:match("^([^|]*)|([^|]*)|([^|]*)|([^|]*)|(.*)$")
  local y, mo, d, h, mi = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
  if y then
    local days = (now - os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })) / 86400
    if days >= MIN_DAYS then
      print(string.format("%-12s %-12s %-10s %5.1f days  %s", id, user, part, days, reason))
      found = found + 1
    end
  end
end
if found == 0 then print(string.format("No jobs pending longer than %d days.", MIN_DAYS)) end
