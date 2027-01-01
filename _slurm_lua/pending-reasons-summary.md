---
layout: script
title: "Count pending jobs by reason"
seo_title: "Count pending jobs by reason (Slurm admin utility)"
description: "Tabulate the reasons jobs are pending, most common first. Shows in seconds whether the queue is waiting on priority, resources, limits or something..."
summary: "Tabulate the reasons jobs are pending, most common first. Shows in seconds whether the queue is waiting on priority, resources, limits or something misconfigured."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "pending-reasons-summary.lua"
download: /assets/slurm-lua/pending-reasons-summary.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua count pending jobs by reason", "slurm admin utilities", "pending reasons summary"]
related:
  - { slug: drained-nodes-report, title: "List drained and down nodes with reason and age" }
  - { slug: long-pending-jobs, title: "Find jobs that have been pending for a long time" }
  - { slug: partition-utilization, title: "Show CPU utilization per partition" }
  - { slug: idle-gpu-report, title: "Report GPU nodes that are idle" }
  - { slug: cap-cpus-per-task, title: "Cap CPUs per task at the node core count" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download pending-reasons-summary.lua](/assets/slurm-lua/pending-reasons-summary.lua){: .download-link} 40 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  pending-reasons-summary.lua
  Count pending jobs by reason

  Tabulate the reasons jobs are pending, most common first. Shows in seconds
  whether the queue is waiting on priority, resources, limits or something
  misconfigured.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/pending-reasons-summary/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local counts, total = {}, 0
for reason in sh("squeue -h -t PD -o '%r'"):gmatch("[^\n]+") do
  counts[reason] = (counts[reason] or 0) + 1
  total = total + 1
end
local rows = {}
for reason, n in pairs(counts) do rows[#rows + 1] = { reason = reason, n = n } end
table.sort(rows, function(a, b) if a.n ~= b.n then return a.n > b.n end return a.reason < b.reason end)
for _, row in ipairs(rows) do
  print(string.format("%7d  %5.1f%%  %s", row.n, 100 * row.n / total, row.reason))
end
if total == 0 then print("No pending jobs.") end
```

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua pending-reasons-summary.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h` prints "Priority\nPriority\nResources\nQOSMaxCpuPer…" | exit 0; prints "3   60.0%  Priority" |
| `squeue -h` prints nothing | exit 0; prints "No pending jobs." |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.

{% endraw %}
