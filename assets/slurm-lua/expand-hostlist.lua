#!/usr/bin/env lua
--[[
  expand-hostlist.lua
  Expand a Slurm hostlist expression in pure Lua

  Expand hostlist expressions such as node[001-003,007],gpu[1-2] into one
  name per line without calling scontrol. A small building block for other
  Lua tools.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/expand-hostlist/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function expand(expr)
  local names = {}
  local depth, start = 0, 1
  local parts = {}
  for i = 1, #expr do
    local c = expr:sub(i, i)
    if c == "[" then depth = depth + 1 elseif c == "]" then depth = depth - 1
    elseif c == "," and depth == 0 then parts[#parts + 1] = expr:sub(start, i - 1); start = i + 1 end
  end
  parts[#parts + 1] = expr:sub(start)
  for _, part in ipairs(parts) do
    local prefix, ranges, suffix = part:match("^([^%[]*)%[([^%]]+)%](.*)$")
    if not prefix then
      if part ~= "" then names[#names + 1] = part end
    else
      for range in ranges:gmatch("[^,]+") do
        local lo, hi = range:match("^(%d+)%-(%d+)$")
        if not lo then lo, hi = range, range end
        for n = tonumber(lo), tonumber(hi) do
          names[#names + 1] = prefix .. string.format("%0" .. #lo .. "d", n) .. suffix
        end
      end
    end
  end
  return names
end

if arg[1] == nil then
  io.stderr:write("usage: expand-hostlist 'node[001-003,007],gpu[1-2]'\n")
  os.exit(2)
end
for _, name in ipairs(expand(arg[1])) do print(name) end
