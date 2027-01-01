---
layout: script
title: "strigger program: alert on controller failover"
seo_title: "strigger program: alert on controller failover"
description: "A trigger program that sends an alert when the backup controller takes over, or the primary resumes."
summary: "A trigger program that sends an alert when the backup controller takes over, or the primary resumes. Failovers are quiet by design, and people should still hear about them."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: notifications
category_title: "Mail, triggers and alerts"
kind_label: "Slurm strigger program in Lua"
code_language: lua
filename: "strigger-ctld-failover-notify.lua"
download: /assets/slurm-lua/strigger-ctld-failover-notify.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm strigger program lua strigger program: alert on controller failover", "slurm mail, triggers and alerts", "strigger ctld failover notify"]
related:
  - { slug: mailprog-log-only, title: "MailProg: log notifications instead of mailing" }
  - { slug: mailprog-webhook, title: "MailProg: send job notifications to a chat webhook" }
  - { slug: mailprog-rate-limit, title: "MailProg: rate-limit mail per recipient" }
  - { slug: mailprog-with-seff, title: "MailProg: add a job efficiency summary to end-of-job mail" }
  - { slug: prologslurmctld-log-start, title: "Log every job start from the controller" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is registered with strigger and runs as the trigger owner on the controller. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download strigger-ctld-failover-notify.lua](/assets/slurm-lua/strigger-ctld-failover-notify.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  strigger-ctld-failover-notify.lua
  strigger program: alert on controller failover

  A trigger program that sends an alert when the backup controller takes
  over, or the primary resumes. Failovers are quiet by design, and people
  should still hear about them.

  Standalone Lua program for Slurm strigger program.
  It is registered with strigger and runs as the trigger owner on the controller.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strigger-ctld-failover-notify/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ADMIN_ADDRESS = "hpc-ops@example.org"

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local what = arg[1] or "controller event"
local host = sh("hostname -s")
local text = string.format("Slurm controller event on %s at %s: %s", host, os.date("%Y-%m-%d %H:%M:%S"), what:gsub("[^%w%s_%-]", ""))
os.execute(string.format("logger -p daemon.crit -t slurm-trigger '%s'", text))
local mail = io.popen(string.format("/bin/mail -s '%s' %s", text, ADMIN_ADDRESS), "w")
if mail ~= nil then
  mail:write(sh("scontrol ping"), "\n")
  mail:close()
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ADMIN_ADDRESS` | `"hpc-ops@example.org"` |  |

## Install

1. Copy the script to the controller, mode 0755, readable by `SlurmUser`.
2. Register it as `SlurmUser` with `strigger --set ... --program=/etc/slurm/strigger-ctld-failover-notify.lua` (the exact flags are in the notes below).
3. Confirm with `strigger --get`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: backup_assumed_control; `hostname -s` prints "ctl2"; `scontrol ping` prints "Slurmctld(primary) at ctl1 is DOWN" | exit 0; runs `Slurm controller event on ctl2 at 2027-01-01 16:00:00: backup_assumed_control`; runs `scontrol ping` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Register one trigger per event and pass a label as the argument, for example: strigger --set --backup_slurmctld_assumed_control --flags=perm --program='/path/script backup_assumed_control'
- Needs a Lua interpreter on both controller hosts.

{% endraw %}
