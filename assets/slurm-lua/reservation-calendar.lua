#!/usr/bin/env lua
--[[
  reservation-calendar.lua
  Print upcoming reservations as a calendar

  List reservations starting in the next days in time order with their nodes
  and duration. Easy to drop into a login message so users see maintenance
  coming.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reservation-calendar/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DAYS_AHEAD = 14

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, rows = os.time(), {}
for line in sh("scontrol show reservation -o"):gmatch("[^\n]+") do
  local name = line:match("ReservationName=(%S+)")
  local y, mo, d, h, mi = line:match("StartTime=(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
  if name and y then
    local start = os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })
    if start >= now and start <= now + DAYS_AHEAD * 86400 then
      rows[#rows + 1] = { start = start, name = name, duration = line:match("Duration=(%S+)") or "?", nodes = line:match(" Nodes=(%S+)") or "?" }
    end
  end
end
table.sort(rows, function(a, b) return a.start < b.start end)
for _, r in ipairs(rows) do
  print(string.format("%s  %-20s %-12s %s", os.date("%a %Y-%m-%d %H:%M", r.start), r.name, r.duration, r.nodes))
end
if #rows == 0 then print(string.format("No reservations start in the next %d days.", DAYS_AHEAD)) end
