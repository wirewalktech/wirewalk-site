#!/usr/bin/env lua
--[[
  drained-nodes-report.lua
  List drained and down nodes with reason and age

  Print every drained or down node with its reason, who set it and how many
  days ago, oldest first. Nodes that have been out for weeks tend to be
  forgotten.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/drained-nodes-report/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local STALE_DAYS = 14 -- nodes out longer than this are flagged with !

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, rows = os.time(), {}
for line in sh("sinfo -h -R -N -o '%N|%T|%H|%u|%E'"):gmatch("[^\n]+") do
  local node, state, stamp, who, reason = line:match("^([^|]*)|([^|]*)|([^|]*)|([^|]*)|(.*)$")
  local y, mo, d, h, mi = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
  if node and y then
    local since = os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })
    rows[#rows + 1] = { node = node, state = state, days = math.floor((now - since) / 86400), who = who, reason = reason }
  end
end
table.sort(rows, function(a, b) if a.days ~= b.days then return a.days > b.days end return a.node < b.node end)
for _, r in ipairs(rows) do
  local flag = r.days >= STALE_DAYS and " !" or ""
  print(string.format("%-12s %-10s %4d d  %-10s %s%s", r.node, r.state, r.days, r.who, r.reason, flag))
end
