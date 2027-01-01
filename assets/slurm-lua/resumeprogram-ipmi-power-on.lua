#!/usr/bin/env lua
--[[
  resumeprogram-ipmi-power-on.lua
  ResumeProgram: power nodes on with IPMI

  Expand the hostlist Slurm passes in and power each node on through its
  BMC. The basic ResumeProgram for on-premises power saving.

  Standalone Lua program for Slurm ResumeProgram.
  It runs as SlurmUser on the controller with a hostlist of nodes to power up.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/resumeprogram-ipmi-power-on/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BMC_SUFFIX = "-bmc" -- BMC hostname is the node name plus this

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
local failed = 0
for node in sh("scontrol show hostnames " .. hostlist):gmatch("[^\n]+") do
  if not run(string.format("sudo -n /usr/local/sbin/bmc-power %s%s on", node, BMC_SUFFIX)) then
    failed = failed + 1
    run(string.format("logger -t resume 'power on failed for %s'", node))
  end
end
os.exit(failed == 0 and 0 or 1)
