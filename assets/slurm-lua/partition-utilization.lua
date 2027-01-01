#!/usr/bin/env lua
--[[
  partition-utilization.lua
  Show CPU utilization per partition

  Print allocated, idle and unavailable CPUs for each partition with a
  percentage and a small bar. A quick capacity view for a terminal or a
  message-of-the-day.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/partition-utilization/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BAR_WIDTH = 20

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

print(string.format("%-12s %8s %8s %8s %6s", "PARTITION", "ALLOC", "IDLE", "OTHER", "USED"))
for line in sh("sinfo -h -o '%R %C'"):gmatch("[^\n]+") do
  local part, alloc, idle, other, total = line:match("^(%S+) (%d+)/(%d+)/(%d+)/(%d+)")
  if part and tonumber(total) > 0 then
    local used = tonumber(alloc) / tonumber(total)
    print(string.format("%-12s %8s %8s %8s %5.0f%% %s", part, alloc, idle, other, used * 100, string.rep("#", math.floor(used * BAR_WIDTH + 0.5))))
  end
end
