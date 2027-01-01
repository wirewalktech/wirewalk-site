#!/usr/bin/env lua
--[[
  node-features-helper-smt.lua
  node_features/helpers script: switch SMT on or off

  A helper for the node_features/helpers plugin that reports whether SMT is
  active and switches it when a job asks for the other setting with
  --constraint=smt_on or smt_off.

  Standalone Lua program for Slurm node_features/helpers script.
  It is called by the node_features/helpers plugin to report or set active node features.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/node-features-helper-smt/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Whole file as a string, or nil when it cannot be read.
local function read_file(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local data = fh:read("*a")
  fh:close()
  return data
end

local control = "/sys/devices/system/cpu/smt/control"
local wanted = arg[1]
if wanted == nil then
  local state = (read_file(control) or ""):gsub("%s+$", "")
  print(state == "on" and "smt_on" or "smt_off")
  os.exit(0)
end
local value = ({ smt_on = "on", smt_off = "off" })[wanted]
if value == nil then os.exit(1) end
local fh = io.open(control, "w")
if fh == nil then os.exit(1) end
fh:write(value, "\n")
fh:close()
os.exit(0)
