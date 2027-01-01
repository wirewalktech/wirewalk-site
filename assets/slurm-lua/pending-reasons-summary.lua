#!/usr/bin/env lua
--[[
  pending-reasons-summary.lua
  Count pending jobs by reason

  Tabulate the reasons jobs are pending, most common first. Shows in seconds
  whether the queue is waiting on priority, resources, limits or something
  misconfigured.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/pending-reasons-summary/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local counts, total = {}, 0
for reason in sh("squeue -h -t PD -o '%r'"):gmatch("[^\n]+") do
  counts[reason] = (counts[reason] or 0) + 1
  total = total + 1
end
local rows = {}
for reason, n in pairs(counts) do rows[#rows + 1] = { reason = reason, n = n } end
table.sort(rows, function(a, b) if a.n ~= b.n then return a.n > b.n end return a.reason < b.reason end)
for _, row in ipairs(rows) do
  print(string.format("%7d  %5.1f%%  %s", row.n, 100 * row.n / total, row.reason))
end
if total == 0 then print("No pending jobs.") end
