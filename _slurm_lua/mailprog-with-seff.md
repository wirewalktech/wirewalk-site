---
layout: script
title: "MailProg: add a job efficiency summary to end-of-job mail"
seo_title: "MailProg: add a job efficiency summary to end-of-job mail"
description: "Send end-of-job notifications with the output of seff in the body, so users see CPU and memory efficiency without having to look it up."
summary: "Send end-of-job notifications with the output of seff in the body, so users see CPU and memory efficiency without having to look it up."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: notifications
category_title: "Mail, triggers and alerts"
kind_label: "Slurm MailProg in Lua"
code_language: lua
filename: "mailprog-with-seff.lua"
download: /assets/slurm-lua/mailprog-with-seff.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm mailprog lua mailprog: add a job efficiency summary to end-of-job mail", "slurm mail, triggers and alerts", "mailprog with seff"]
related:
  - { slug: mailprog-domain-filter, title: "MailProg: deliver only to approved mail domains" }
  - { slug: strigger-node-down-notify, title: "strigger program: alert when nodes go down" }
  - { slug: strigger-ctld-failover-notify, title: "strigger program: alert on controller failover" }
  - { slug: mailprog-log-only, title: "MailProg: log notifications instead of mailing" }
  - { slug: default-mail-domain, title: "Complete bare user names in --mail-user" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download mailprog-with-seff.lua](/assets/slurm-lua/mailprog-with-seff.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAILER` | `"/bin/mail"` |  |
| `SEFF` | `"/usr/bin/seff"` | from the Slurm contribs package |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
MailProg=/etc/slurm/mailprog-with-seff.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… alice@example.org; `seff 4242` prints "CPU Efficiency: 12%" | exit 0; runs `/usr/bin/seff 4242`; runs `/bin/mail -s 'Slurm Job_id=4242` |
| arguments: -s Slurm Job_id=4242 Name=relax Began, Queued time 0… alice@example.org | exit 0; runs `/bin/mail`; does not run `seff` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- slurmctld runs MailProg as SlurmUser once per notification, with the arguments of /bin/mail: -s <subject> <recipient>.
- Needs a Lua interpreter on the controller host.
- seff queries accounting. Right at job end the numbers can still be incomplete.

{% endraw %}
