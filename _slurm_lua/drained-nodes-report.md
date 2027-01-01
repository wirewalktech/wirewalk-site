---
layout: script
title: "List drained and down nodes with reason and age"
seo_title: "List drained and down nodes with reason and age"
description: "Print every drained or down node with its reason, who set it and how many days ago, oldest first. Nodes that have been out for weeks tend to be forgotten."
summary: "Print every drained or down node with its reason, who set it and how many days ago, oldest first. Nodes that have been out for weeks tend to be forgotten."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "drained-nodes-report.lua"
download: /assets/slurm-lua/drained-nodes-report.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua list drained and down nodes with reason and age", "slurm admin utilities", "drained nodes report"]
related:
  - { slug: long-pending-jobs, title: "Find jobs that have been pending for a long time" }
  - { slug: partition-utilization, title: "Show CPU utilization per partition" }
  - { slug: idle-gpu-report, title: "Report GPU nodes that are idle" }
  - { slug: user-time-limit-accuracy, title: "Report how well users estimate walltime" }
  - { slug: strigger-node-down-notify, title: "strigger program: alert when nodes go down" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download drained-nodes-report.lua](/assets/slurm-lua/drained-nodes-report.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  drained-nodes-report.lua
  List drained and down nodes with reason and age

  Print every drained or down node with its reason, who set it and how many
  days ago, oldest first. Nodes that have been out for weeks tend to be
  forgotten.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/drained-nodes-report/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local STALE_DAYS = 14 -- nodes out longer than this are flagged with !

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, rows = os.time(), {}
for line in sh("sinfo -h -R -N -o '%N|%T|%H|%u|%E'"):gmatch("[^\n]+") do
  local node, state, stamp, who, reason = line:match("^([^|]*)|([^|]*)|([^|]*)|([^|]*)|(.*)$")
  local y, mo, d, h, mi = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
  if node and y then
    local since = os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })
    rows[#rows + 1] = { node = node, state = state, days = math.floor((now - since) / 86400), who = who, reason = reason }
  end
end
table.sort(rows, function(a, b) if a.days ~= b.days then return a.days > b.days end return a.node < b.node end)
for _, r in ipairs(rows) do
  local flag = r.days >= STALE_DAYS and " !" or ""
  print(string.format("%-12s %-10s %4d d  %-10s %s%s", r.node, r.state, r.days, r.who, r.reason, flag))
end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `STALE_DAYS` | `14` | nodes out longer than this are flagged with ! |

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua drained-nodes-report.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `sinfo -h -R` prints "node017\|drained\|2026-12-01T09:00:00\|root\|ba…" | exit 0; prints "node017      drained      31 d  root       bad DIMM !" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.

{% endraw %}
