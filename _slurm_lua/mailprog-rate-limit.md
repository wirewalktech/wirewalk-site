---
layout: script
title: "MailProg: rate-limit mail per recipient"
seo_title: "MailProg: rate-limit mail per recipient"
description: "Forward notifications to the real mailer but cap how many each recipient gets per hour, counting in small state files."
summary: "Forward notifications to the real mailer but cap how many each recipient gets per hour, counting in small state files. Protects the mail relay from array-job floods."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: notifications
category_title: "Mail, triggers and alerts"
kind_label: "Slurm MailProg in Lua"
code_language: lua
filename: "mailprog-rate-limit.lua"
download: /assets/slurm-lua/mailprog-rate-limit.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm mailprog lua mailprog: rate-limit mail per recipient", "slurm mail, triggers and alerts", "mailprog rate limit"]
related:
  - { slug: mailprog-with-seff, title: "MailProg: add a job efficiency summary to end-of-job mail" }
  - { slug: mailprog-domain-filter, title: "MailProg: deliver only to approved mail domains" }
  - { slug: strigger-node-down-notify, title: "strigger program: alert when nodes go down" }
  - { slug: strigger-ctld-failover-notify, title: "strigger program: alert on controller failover" }
  - { slug: default-mail-domain, title: "Complete bare user names in --mail-user" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download mailprog-rate-limit.lua](/assets/slurm-lua/mailprog-rate-limit.lua){: .download-link} 46 lines, Lua 5.1 to 5.4.

```lua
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAILER` | `"/bin/mail"` |  |
| `STATE_DIR` | `"/var/spool/slurm/mail_state"` | must exist and be writable by SlurmUser |
| `MAX_PER_HOUR` | `20` |  |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
MailProg=/etc/slurm/mailprog-rate-limit.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… alice@example.org | exit 0; runs `/bin/mail -s 'Slurm Job_id=4242`; writes "1" to /var/spool/slurm/mail_state/alice@example.org.2027010116 |
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… alice@example.org; /var/spool/slurm/mail_state/alice@example.org.2027010116 contains "20" | exit 0; does not run `/bin/mail` |
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… alice@example.org; /var/spool/slurm/mail_state/alice@example.org.2027010116 contains "19" | exit 0; runs `further job mail this hour is suppressed` |
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… a'; rm -rf / | exit 0; does not run `/bin/mail` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 4 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- slurmctld runs MailProg as SlurmUser once per notification, with the arguments of /bin/mail: -s <subject> <recipient>.
- Needs a Lua interpreter on the controller host.
- Old state files accumulate. Clean the directory from cron, for example with tmpwatch.

{% endraw %}
