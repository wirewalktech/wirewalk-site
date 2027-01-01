#!/usr/bin/env lua
--[[
  mailprog-domain-filter.lua
  MailProg: deliver only to approved mail domains

  Pass notifications to the real mailer only when the recipient is in an
  approved domain, and log the rest. The last line of defense against the
  scheduler relaying mail outside.

  Standalone Lua program for Slurm MailProg.
  It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/mailprog-domain-filter/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAILER = "/bin/mail"
local DOMAINS = { ["example.org"] = true }
local DEFAULT_DOMAIN = "example.org" -- added to bare user names

local subject, recipient = arg[2] or "", arg[3] or ""
local domain = recipient:match("@([%w%.%-]+)$")
if not recipient:match("^[%w%._%+%-]+@?[%w%.%-]*$") or (domain ~= nil and not DOMAINS[domain:lower()]) then
  os.execute(string.format("logger -t mailprog 'dropped job mail to %s'", recipient:gsub("[^%w@%._%-]", "")))
  os.exit(0)
end
if domain == nil then recipient = recipient .. "@" .. DEFAULT_DOMAIN end
os.execute(string.format("%s -s '%s' '%s' </dev/null", MAILER, subject:gsub("'", ""), recipient))
os.exit(0)
