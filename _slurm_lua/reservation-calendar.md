---
layout: script
title: "Print upcoming reservations as a calendar"
seo_title: "Print upcoming reservations as a calendar"
description: "List reservations starting in the next days in time order with their nodes and duration. Easy to drop into a login message so users see maintenance coming."
summary: "List reservations starting in the next days in time order with their nodes and duration. Easy to drop into a login message so users see maintenance coming."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "reservation-calendar.lua"
download: /assets/slurm-lua/reservation-calendar.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua print upcoming reservations as a calendar", "slurm admin utilities", "reservation calendar"]
related:
  - { slug: queue-summary-by-user, title: "Summarize the queue by user" }
  - { slug: pending-reasons-summary, title: "Count pending jobs by reason" }
  - { slug: drained-nodes-report, title: "List drained and down nodes with reason and age" }
  - { slug: long-pending-jobs, title: "Find jobs that have been pending for a long time" }
  - { slug: block-reservation-for-batch-arrays, title: "Keep job arrays out of course reservations" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download reservation-calendar.lua](/assets/slurm-lua/reservation-calendar.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  reservation-calendar.lua
  Print upcoming reservations as a calendar

  List reservations starting in the next days in time order with their nodes
  and duration. Easy to drop into a login message so users see maintenance
  coming.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reservation-calendar/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DAYS_AHEAD = 14

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, rows = os.time(), {}
for line in sh("scontrol show reservation -o"):gmatch("[^\n]+") do
  local name = line:match("ReservationName=(%S+)")
  local y, mo, d, h, mi = line:match("StartTime=(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
  if name and y then
    local start = os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })
    if start >= now and start <= now + DAYS_AHEAD * 86400 then
      rows[#rows + 1] = { start = start, name = name, duration = line:match("Duration=(%S+)") or "?", nodes = line:match(" Nodes=(%S+)") or "?" }
    end
  end
end
table.sort(rows, function(a, b) return a.start < b.start end)
for _, r in ipairs(rows) do
  print(string.format("%s  %-20s %-12s %s", os.date("%a %Y-%m-%d %H:%M", r.start), r.name, r.duration, r.nodes))
end
if #rows == 0 then print(string.format("No reservations start in the next %d days.", DAYS_AHEAD)) end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DAYS_AHEAD` | `14` |  |

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua reservation-calendar.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `scontrol show reservation` prints "ReservationName=maint-jan StartTime=2027-01…" | exit 0; prints "Tue 2027-01-05 08:00  maint-jan            10:00:00     node[001-064]"; prints nothing containing "old" |
| no job environment | exit 0; prints "No reservations start in the next 14 days." |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.

{% endraw %}
