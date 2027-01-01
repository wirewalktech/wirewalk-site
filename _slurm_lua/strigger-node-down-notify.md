---
layout: script
title: "strigger program: alert when nodes go down"
seo_title: "strigger program: alert when nodes go down"
description: "A trigger program that records nodes going down, with the reason Slurm holds for each, and sends one summary message."
summary: "A trigger program that records nodes going down, with the reason Slurm holds for each, and sends one summary message. Register it once with strigger --down --flags=perm."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: notifications
category_title: "Mail, triggers and alerts"
kind_label: "Slurm strigger program in Lua"
code_language: lua
filename: "strigger-node-down-notify.lua"
download: /assets/slurm-lua/strigger-node-down-notify.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm strigger program lua strigger program: alert when nodes go down", "slurm mail, triggers and alerts", "strigger node down notify"]
related:
  - { slug: strigger-ctld-failover-notify, title: "strigger program: alert on controller failover" }
  - { slug: mailprog-log-only, title: "MailProg: log notifications instead of mailing" }
  - { slug: mailprog-webhook, title: "MailProg: send job notifications to a chat webhook" }
  - { slug: mailprog-rate-limit, title: "MailProg: rate-limit mail per recipient" }
  - { slug: drained-nodes-report, title: "List drained and down nodes with reason and age" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is registered with strigger and runs as the trigger owner on the controller. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download strigger-node-down-notify.lua](/assets/slurm-lua/strigger-node-down-notify.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  strigger-node-down-notify.lua
  strigger program: alert when nodes go down

  A trigger program that records nodes going down, with the reason Slurm
  holds for each, and sends one summary message. Register it once with
  strigger --down --flags=perm.

  Standalone Lua program for Slurm strigger program.
  It is registered with strigger and runs as the trigger owner on the controller.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/strigger-node-down-notify/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ADMIN_ADDRESS = "hpc-ops@example.org"
local LOG_FILE = "/var/log/slurm/node_down.log"

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local nodes = arg[1] or ""
if nodes == "" or nodes:find("[^%w%[%]%-,_%.]") then os.exit(0) end
local lines = {}
for line in sh("sinfo -h -N -n " .. nodes .. " -o '%N %T %E'"):gmatch("[^\n]+") do lines[#lines + 1] = line end
local fh = io.open(LOG_FILE, "a")
if fh ~= nil then
  for _, line in ipairs(lines) do fh:write(os.date("%Y-%m-%dT%H:%M:%S "), "DOWN ", line, "\n") end
  fh:close()
end
local mail = io.popen(string.format("/bin/mail -s 'Slurm: nodes down: %s' %s", nodes, ADMIN_ADDRESS), "w")
if mail ~= nil then
  mail:write(table.concat(lines, "\n"), "\n")
  mail:close()
end
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `ADMIN_ADDRESS` | `"hpc-ops@example.org"` |  |
| `LOG_FILE` | `"/var/log/slurm/node_down.log"` |  |

## Install

1. Copy the script to the controller, mode 0755, readable by `SlurmUser`.
2. Register it as `SlurmUser` with `strigger --set ... --program=/etc/slurm/strigger-node-down-notify.lua` (the exact flags are in the notes below).
3. Confirm with `strigger --get`.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: node[017-018]; `sinfo -h -N -n node[017-018]` prints "node017 down* Not responding\nnode018 down*…" | exit 0; runs `/bin/mail -s 'Slurm: nodes down: node[017-018]' hpc-ops@example.org`; writes "DOWN node017 down* Not responding" to /var/log/slurm/node_down.log |
| arguments: node1; id | exit 0; does not run `sinfo` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Register as SlurmUser: strigger --set --node --down --flags=perm --program=/path/to/this/script
- Needs a Lua interpreter on the controller host.

{% endraw %}
