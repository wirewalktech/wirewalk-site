#!/usr/bin/env lua
--[[
  prolog-create-job-scratch.lua
  Create a per-job scratch directory in the Prolog

  Create a private scratch directory for the job on the node's local disk,
  owned by the job user, before the job starts. Pair it with a TaskProlog
  that points TMPDIR at it.

  Standalone Lua program for Slurm Prolog.
  It runs as root on each compute node before the job's first step.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/prolog-create-job-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local TAG = "prolog-create-job-scratch"  -- syslog tag
local SCRATCH_ROOT = "/local/scratch" -- node-local filesystem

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

-- Send a line to syslog so it shows up next to slurmd messages.
local function log(fmt, ...)
  local msg = string.format(fmt, ...)
  os.execute("logger -t " .. TAG .. " -- '" .. msg:gsub("'", "") .. "'")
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

-- Accept only plain job ids and user names before putting them in a path or command.
local function safe_id(value)
  return value ~= nil and value:match("^[%w_%.%-]+$") ~= nil and not value:find("..", 1, true)
end

local job, uid, gid = env("SLURM_JOB_ID"), env("SLURM_JOB_UID"), env("SLURM_JOB_GID", "")
if not (safe_id(job) and safe_id(uid)) then
  log("missing or malformed SLURM_JOB_ID/SLURM_JOB_UID")
  os.exit(1)
end
local dir = SCRATCH_ROOT .. "/" .. job
local owner = uid
if safe_id(gid) then owner = uid .. ":" .. gid end
if not (run("mkdir -p -m 0700 " .. dir) and run("chown " .. owner .. " " .. dir)) then
  log("could not create %s", dir)
  drain("prolog: cannot create job scratch in " .. SCRATCH_ROOT)
  os.exit(1)
end
os.exit(0)
