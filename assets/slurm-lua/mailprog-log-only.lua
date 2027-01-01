#!/usr/bin/env lua
--[[
  mailprog-log-only.lua
  MailProg: log notifications instead of mailing

  A MailProg replacement that appends each notification to a log file and
  sends nothing. For clusters with no mail relay, it keeps --mail-type
  harmless and leaves a record.

  Standalone Lua program for Slurm MailProg.
  It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/mailprog-log-only/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local LOG_FILE = "/var/log/slurm/job_mail.log"

local subject, recipient = arg[2] or "", arg[3] or ""
local fh = io.open(LOG_FILE, "a")
if fh ~= nil then
  fh:write(string.format("%s to=%s %s\n", os.date("%Y-%m-%dT%H:%M:%S"), recipient, subject))
  fh:close()
end
os.exit(0)
