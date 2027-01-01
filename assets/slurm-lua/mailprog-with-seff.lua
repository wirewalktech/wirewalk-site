#!/usr/bin/env lua
--[[
  mailprog-with-seff.lua
  MailProg: add a job efficiency summary to end-of-job mail

  Send end-of-job notifications with the output of seff in the body, so
  users see CPU and memory efficiency without having to look it up.

  Standalone Lua program for Slurm MailProg.
  It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/mailprog-with-seff/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAILER = "/bin/mail"
local SEFF = "/usr/bin/seff" -- from the Slurm contribs package

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local subject, recipient = arg[2] or "", arg[3] or ""
local job = subject:match("Job_id=(%d+)")
if not recipient:match("^[%w%._%+%-]+@?[%w%.%-]*$") then os.exit(0) end
local body = ""
if job ~= nil and (subject:find("Ended", 1, true) or subject:find("Failed", 1, true)) then
  body = sh(SEFF .. " " .. job)
end
local mail = io.popen(string.format("%s -s '%s' '%s'", MAILER, subject:gsub("'", ""), recipient), "w")
if mail ~= nil then
  mail:write(body, "\n")
  mail:close()
end
os.exit(0)
