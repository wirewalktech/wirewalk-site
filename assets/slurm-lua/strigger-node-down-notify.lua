#!/usr/bin/env lua
--[[
  strigger-node-down-notify.lua
  strigger program: alert when nodes go down

  A trigger program that records nodes going down, with the reason Slurm
  holds for each, and sends one summary message. Register it once with
  strigger --down --flags=perm.

  Standalone Lua program for Slurm strigger program.
  It is registered with strigger and runs as the trigger owner on the controller.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strigger-node-down-notify/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ADMIN_ADDRESS = "hpc-ops@example.org"
local LOG_FILE = "/var/log/slurm/node_down.log"

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local nodes = arg[1] or ""
if nodes == "" or nodes:find("[^%w%[%]%-,_%.]") then os.exit(0) end
local lines = {}
for line in sh("sinfo -h -N -n " .. nodes .. " -o '%N %T %E'"):gmatch("[^\n]+") do lines[#lines + 1] = line end
local fh = io.open(LOG_FILE, "a")
if fh ~= nil then
  for _, line in ipairs(lines) do fh:write(os.date("%Y-%m-%dT%H:%M:%S "), "DOWN ", line, "\n") end
  fh:close()
end
local mail = io.popen(string.format("/bin/mail -s 'Slurm: nodes down: %s' %s", nodes, ADMIN_ADDRESS), "w")
if mail ~= nil then
  mail:write(table.concat(lines, "\n"), "\n")
  mail:close()
end
os.exit(0)
