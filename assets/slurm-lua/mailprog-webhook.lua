#!/usr/bin/env lua
--[[
  mailprog-webhook.lua
  MailProg: send job notifications to a chat webhook

  Post each job notification to a chat webhook instead of email, naming the
  recipient in the message. The request is backgrounded with a timeout.

  Standalone Lua program for Slurm MailProg.
  It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/mailprog-webhook/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WEBHOOK_URL = "https://chat.example.org/hooks/REPLACE_ME"

local subject, recipient = arg[2] or "", arg[3] or ""
local text = (recipient .. ": " .. subject):gsub("[^%w%s%.,:=@_%-]", "")
os.execute(string.format("curl -m 5 -s -X POST -H 'Content-Type: application/json' -d '{\"text\":\"%s\"}' '%s' >/dev/null 2>&1 &", text, WEBHOOK_URL))
os.exit(0)
