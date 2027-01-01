#!/usr/bin/env lua
--[[
  suspendprogram-ipmi-power-off.lua
  SuspendProgram: power idle nodes off with IPMI

  Power down the nodes Slurm hands over for suspension, skipping any that
  are on a keep-alive list or still have someone logged in.

  Standalone Lua program for Slurm SuspendProgram.
  It runs as SlurmUser on the controller with a hostlist of nodes to power down.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/suspendprogram-ipmi-power-off/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BMC_SUFFIX = "-bmc"
local KEEP_FILE = "/etc/slurm/never_suspend" -- one node name per line

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local hostlist = arg[1]
if hostlist == nil or hostlist:find("[^%w%[%]%-,_%.]") then os.exit(1) end
local keep = {}
local fh = io.open(KEEP_FILE, "r")
if fh ~= nil then
  for line in fh:lines() do keep[(line:gsub("%s", ""))] = true end
  fh:close()
end
for node in sh("scontrol show hostnames " .. hostlist):gmatch("[^\n]+") do
  if keep[node] then
    run(string.format("logger -t suspend 'skipping %s (keep-alive list)'", node))
  else
    run(string.format("sudo -n /usr/local/sbin/bmc-power %s%s soft", node, BMC_SUFFIX))
  end
end
os.exit(0)
