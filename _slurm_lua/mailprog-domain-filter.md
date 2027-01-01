---
layout: script
title: "MailProg: deliver only to approved mail domains"
seo_title: "MailProg: deliver only to approved mail domains"
description: "Pass notifications to the real mailer only when the recipient is in an approved domain, and log the rest."
summary: "Pass notifications to the real mailer only when the recipient is in an approved domain, and log the rest. The last line of defense against the scheduler relaying mail outside."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: notifications
category_title: "Mail, triggers and alerts"
kind_label: "Slurm MailProg in Lua"
code_language: lua
filename: "mailprog-domain-filter.lua"
download: /assets/slurm-lua/mailprog-domain-filter.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm mailprog lua mailprog: deliver only to approved mail domains", "slurm mail, triggers and alerts", "mailprog domain filter"]
related:
  - { slug: strigger-node-down-notify, title: "strigger program: alert when nodes go down" }
  - { slug: strigger-ctld-failover-notify, title: "strigger program: alert on controller failover" }
  - { slug: mailprog-log-only, title: "MailProg: log notifications instead of mailing" }
  - { slug: mailprog-webhook, title: "MailProg: send job notifications to a chat webhook" }
  - { slug: restrict-mail-domains, title: "Allow job email only to approved domains" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is called by slurmctld as SlurmUser in place of /bin/mail: -s subject recipient. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download mailprog-domain-filter.lua](/assets/slurm-lua/mailprog-domain-filter.lua){: .download-link} 33 lines, Lua 5.1 to 5.4.

```lua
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
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MAILER` | `"/bin/mail"` |  |
| `DOMAINS` | `{ ["example.org"] = true }` |  |
| `DEFAULT_DOMAIN` | `"example.org"` | added to bare user names |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
MailProg=/etc/slurm/mailprog-domain-filter.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… alice@example.org | exit 0; runs `/bin/mail -s` |
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… alice | exit 0; runs `'alice@example.org'` |
| arguments: -s Slurm Job_id=4242 Name=relax Failed, Run time 00:… x@evil.test | exit 0; runs `dropped job mail to x@evil.test`; does not run `/bin/mail` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- slurmctld runs MailProg as SlurmUser once per notification, with the arguments of /bin/mail: -s <subject> <recipient>.
- Needs a Lua interpreter on the controller host.

{% endraw %}
