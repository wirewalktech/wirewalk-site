#!/usr/bin/env lua
--[[
  epilog-drain-on-full-disk.lua
  Drain the node if local disk is full after a job

  Check local scratch after each job and drain the node when it is nearly
  full, so the next job is not started on a node that cannot write temporary
  files.

  Standalone Lua program for Slurm Epilog.
  It runs as root on each compute node after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilog-drain-on-full-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PATH = "/tmp"
local MAX_USED_PERCENT = 95

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

-- Drain this node with a reason an operator can act on.
local function drain(reason)
  local node = os.getenv("SLURMD_NODENAME") or sh("hostname -s")
  os.execute(string.format("scontrol update NodeName=%s State=DRAIN Reason='%s'",
                           node, reason:gsub("'", "")))
end

local used = tonumber(sh(string.format("df -P %s | awk 'NR==2 {gsub(\"%%\", \"\", $5); print $5}'", PATH)))
if used ~= nil and used >= MAX_USED_PERCENT then
  drain(string.format("epilog: %s is %d%% full after job %s", PATH, used, env("SLURM_JOB_ID", "?")))
end
os.exit(0)
