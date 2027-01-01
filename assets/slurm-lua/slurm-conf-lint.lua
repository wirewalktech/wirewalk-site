#!/usr/bin/env lua
--[[
  slurm-conf-lint.lua
  Check slurm.conf for common omissions

  Read slurm.conf and report settings that are commonly forgotten or left at
  risky defaults, such as missing health checks, no task plugin or unlimited
  job arrays.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/slurm-conf-lint/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local path = arg[1] or "/etc/slurm/slurm.conf"
local fh = io.open(path, "r")
if fh == nil then
  io.stderr:write("cannot read " .. path .. "\n")
  os.exit(2)
end
local conf = {}
for line in fh:lines() do
  local key, value = line:match("^%s*([%a_]+)%s*=%s*([^#]-)%s*$")
  if key then conf[key:lower()] = value end
end
fh:close()
local findings = {}
local function check(ok, text) if not ok then findings[#findings + 1] = text end end
check(conf.healthcheckprogram ~= nil, "HealthCheckProgram is not set: bad nodes keep accepting jobs")
check((conf.taskplugin or ""):find("cgroup", 1, true) ~= nil, "TaskPlugin has no task/cgroup: jobs are not confined to their cores")
check((conf.proctracktype or ""):find("cgroup", 1, true) ~= nil, "ProctrackType is not proctrack/cgroup: stray processes can escape job cleanup")
check(conf.jobacctgathertype ~= nil and conf.jobacctgathertype ~= "jobacct_gather/none", "JobAcctGatherType is none: no per-job usage data")
check(conf.returntoservice ~= nil, "ReturnToService is not set: nodes stay down after every reboot until resumed by hand")
check((conf.selecttypeparameters or ""):find("Memory", 1, true) ~= nil, "SelectTypeParameters does not track Memory: memory is not a scheduled resource")
check(conf.accountingstorageenforce ~= nil, "AccountingStorageEnforce is not set: limits and associations are not enforced")
check(conf.epilog ~= nil, "No Epilog: nothing cleans up after jobs")
check(tonumber(conf.maxarraysize or "1001") <= 100001, "MaxArraySize is very large: one user can create enormous arrays")
for _, text in ipairs(findings) do print("WARN  " .. text) end
print(string.format("%d finding(s) in %s", #findings, path))
os.exit(#findings > 0 and 1 or 0)
