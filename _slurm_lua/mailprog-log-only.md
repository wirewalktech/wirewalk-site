---
layout: script
title: "MailProg: log notifications instead of mailing"
seo_title: "MailProg: log notifications instead of mailing"
description: "A MailProg replacement that appends each notification to a log file and sends nothing. For clusters with no mail relay, it keeps --mail-type harmless and..."
summary: "A MailProg replacement that appends each notification to a log file and sends nothing. For clusters with no mail relay, it keeps --mail-type harmless and leaves a record."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: notifications
category_title: "Mail, triggers and alerts"
kind_label: "Slurm MailProg in Lua"
code_language: lua
filename: "mailprog-log-only.lua"
download: /assets/slurm-lua/mailprog-log-only.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm mailprog lua mailprog: log notifications instead of mailing", "slurm mail, triggers and alerts", "mailprog log only"]
related:
  - { slug: mailprog-webhook, title: "MailProg: send job notifications to a chat webhook" }
  - { slug: mailprog-rate-limit, title: "MailProg: rate-limit mail per recipient" }
  - { slug: mailprog-with-seff, title: "MailProg: add a job efficiency summary to end-of-job mail" }
  - { slug: mailprog-domain-filter, title: "MailProg: deliver only to approved mail domains" }
  - { slug: clamp-time-limit, title: "Lower oversized time limits instead of rejecting" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download mailprog-log-only.lua](/assets/slurm-lua/mailprog-log-only.lua){: .download-link} 29 lines, Lua 5.1 to 5.4.

```lua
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `LOG_FILE` | `"/var/log/slurm/job_mail.log"` |  |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
MailProg=/etc/slurm/mailprog-log-only.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… alice@example.org | exit 0; writes "to=alice@example.org Slurm Job_id=4242 Name=relax Failed" to /var/log/slurm/job_mail.log |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- slurmctld runs MailProg as SlurmUser once per notification, with the arguments of /bin/mail: -s <subject> <recipient>.
- Needs a Lua interpreter on the controller host.

{% endraw %}
