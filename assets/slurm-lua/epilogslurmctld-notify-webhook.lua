#!/usr/bin/env lua
--[[
  epilogslurmctld-notify-webhook.lua
  Post failed jobs to a chat webhook

  Send a short message to a chat webhook when a job in a watched partition
  ends with a non-zero exit code. The request runs in the background with a
  timeout so the controller never waits.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-notify-webhook/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WEBHOOK_URL = "https://chat.example.org/hooks/REPLACE_ME"
local WATCHED = { gpu = true, long = true } -- partitions worth an alert

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local code = env("SLURM_JOB_EXIT_CODE2", "0:0")
if code == "0:0" or not WATCHED[env("SLURM_JOB_PARTITION", "")] then os.exit(0) end
local text = string.format("Job %s (%s, user %s) failed with exit code %s on %s", env("SLURM_JOB_ID", "?"),
                           env("SLURM_JOB_NAME", "?"), env("SLURM_JOB_USER", "?"), code, env("SLURM_JOB_NODELIST", "?"))
text = text:gsub("[^%w%s%.,:%(%)%[%]%-_]", "")
run(string.format("curl -m 5 -s -X POST -H 'Content-Type: application/json' -d '{\"text\":\"%s\"}' '%s' >/dev/null 2>&1 &", text, WEBHOOK_URL))
os.exit(0)
