#!/usr/bin/env lua
--[[
  queue-summary-by-user.lua
  Summarize the queue by user

  Print running and pending job counts and CPUs for each user, busiest
  first. The one-screen answer to who is using the cluster right now.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/queue-summary-by-user/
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

local users = {}
for line in sh("squeue -h -o '%u %t %C'"):gmatch("[^\n]+") do
  local user, state, cpus = line:match("^(%S+) (%S+) (%d+)")
  if user then
    local u = users[user] or { name = user, run = 0, pend = 0, run_cpus = 0, pend_cpus = 0 }
    users[user] = u
    if state == "R" then u.run = u.run + 1; u.run_cpus = u.run_cpus + tonumber(cpus)
    elseif state == "PD" then u.pend = u.pend + 1; u.pend_cpus = u.pend_cpus + tonumber(cpus) end
  end
end
local rows = {}
for _, u in pairs(users) do rows[#rows + 1] = u end
table.sort(rows, function(a, b) if a.run_cpus ~= b.run_cpus then return a.run_cpus > b.run_cpus end return a.name < b.name end)
print(string.format("%-14s %8s %10s %8s %10s", "USER", "RUNNING", "RUN_CPUS", "PENDING", "PEND_CPUS"))
for _, u in ipairs(rows) do
  print(string.format("%-14s %8d %10d %8d %10d", u.name, u.run, u.run_cpus, u.pend, u.pend_cpus))
end
