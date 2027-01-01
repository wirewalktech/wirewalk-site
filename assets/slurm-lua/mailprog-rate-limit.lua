#!/usr/bin/env lua
--[[
  mailprog-rate-limit.lua
  MailProg: rate-limit mail per recipient

  Forward notifications to the real mailer but cap how many each recipient
  gets per hour, counting in small state files. Protects the mail relay from
  array-job floods.

  Standalone Lua program for Slurm MailProg.
  It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/mailprog-rate-limit/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAILER = "/bin/mail"
local STATE_DIR = "/var/spool/slurm/mail_state" -- must exist and be writable by SlurmUser
local MAX_PER_HOUR = 20

-- Whole file as a string, or nil when it cannot be read.
local function read_file(path)
  local fh = io.open(path, "r")
  if fh == nil then return nil end
  local data = fh:read("*a")
  fh:close()
  return data
end

local subject, recipient = arg[2] or "", arg[3] or ""
if not recipient:match("^[%w%._%+%-]+@?[%w%.%-]*$") then os.exit(0) end
local state = string.format("%s/%s.%s", STATE_DIR, recipient, os.date("%Y%m%d%H"))
local count = tonumber(read_file(state) or "") or 0
local fh = io.open(state, "w")
if fh ~= nil then
  fh:write(string.format("%d\n", count + 1))
  fh:close()
end
if count >= MAX_PER_HOUR then os.exit(0) end
if count == MAX_PER_HOUR - 1 then subject = subject .. " (further job mail this hour is suppressed)" end
os.execute(string.format("%s -s '%s' '%s' </dev/null", MAILER, subject:gsub("'", ""), recipient))
os.exit(0)
