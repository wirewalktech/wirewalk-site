#!/usr/bin/env lua
--[[
  user-time-limit-accuracy.lua
  Report how well users estimate walltime

  For each user, compare elapsed time with requested time over recently
  completed jobs and print the average percentage used. Shows who would
  benefit most from tighter time limits.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/user-time-limit-accuracy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DAYS = 7
local MIN_JOBS = 2 -- ignore users with fewer completed jobs

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local users = {}
local cmd = string.format("sacct -a -X -n -P -S now-%ddays -s CD -o User,ElapsedRaw,TimelimitRaw", DAYS)
for line in sh(cmd):gmatch("[^\n]+") do
  local user, elapsed, limit = line:match("^([^|]+)|(%d+)|(%d+)$")
  if user and tonumber(limit) > 0 then
    local u = users[user] or { name = user, jobs = 0, elapsed = 0, limit = 0 }
    users[user] = u
    u.jobs, u.elapsed, u.limit = u.jobs + 1, u.elapsed + tonumber(elapsed), u.limit + tonumber(limit) * 60
  end
end
local rows = {}
for _, u in pairs(users) do if u.jobs >= MIN_JOBS then rows[#rows + 1] = u end end
table.sort(rows, function(a, b) return a.elapsed / a.limit < b.elapsed / b.limit end)
print(string.format("%-14s %6s %12s", "USER", "JOBS", "TIME_USED"))
for _, u in ipairs(rows) do print(string.format("%-14s %6d %11.0f%%", u.name, u.jobs, 100 * u.elapsed / u.limit)) end
