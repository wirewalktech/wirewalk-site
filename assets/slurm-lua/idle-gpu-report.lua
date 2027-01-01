#!/usr/bin/env lua
--[[
  idle-gpu-report.lua
  Report GPU nodes that are idle

  List nodes that have GPUs and are currently idle, with their GPU type and
  count. Useful for pointing waiting users at free hardware, or for spotting
  GPUs nobody can reach.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/idle-gpu-report/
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

local seen = {}

local found = 0
for line in sh("sinfo -h -N -t idle -o '%N|%G|%P'"):gmatch("[^\n]+") do
  local node, gres, part = line:match("^([^|]*)|([^|]*)|(.*)$")
  local gpus = gres and gres:match("gpu:[^,]*")
  if gpus and not seen[node] then
    seen[node] = true
    print(string.format("%-12s %-20s %s", node, gpus:gsub("%(.*$", ""), part))
    found = found + 1
  end
end
print(string.format("%d idle GPU node(s)", found))
