#!/usr/bin/env lua
--[[
  taskprolog-unset-proxy.lua
  Unset proxy variables inside jobs

  Remove http_proxy and related variables from every task's environment on
  clusters where compute nodes reach the network directly and a login-node
  proxy setting only breaks things.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-unset-proxy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local VARS = { "http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ftp_proxy", "all_proxy" }

for _, name in ipairs(VARS) do
  if os.getenv(name) ~= nil then print("unset " .. name) end
end
