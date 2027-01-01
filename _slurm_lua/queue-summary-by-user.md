---
layout: script
title: "Summarize the queue by user"
seo_title: "Summarize the queue by user (Slurm admin utility)"
description: "Print running and pending job counts and CPUs for each user, busiest first. The one-screen answer to who is using the cluster right now."
summary: "Print running and pending job counts and CPUs for each user, busiest first. The one-screen answer to who is using the cluster right now."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "queue-summary-by-user.lua"
download: /assets/slurm-lua/queue-summary-by-user.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua summarize the queue by user", "slurm admin utilities", "queue summary by user"]
related:
  - { slug: pending-reasons-summary, title: "Count pending jobs by reason" }
  - { slug: drained-nodes-report, title: "List drained and down nodes with reason and age" }
  - { slug: long-pending-jobs, title: "Find jobs that have been pending for a long time" }
  - { slug: partition-utilization, title: "Show CPU utilization per partition" }
  - { slug: block-cpu-freq-requests, title: "Block user --cpu-freq requests" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download queue-summary-by-user.lua](/assets/slurm-lua/queue-summary-by-user.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  queue-summary-by-user.lua
  Summarize the queue by user

  Print running and pending job counts and CPUs for each user, busiest
  first. The one-screen answer to who is using the cluster right now.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/queue-summary-by-user/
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

local users = {}
for line in sh("squeue -h -o '%u %t %C'"):gmatch("[^\n]+") do
  local user, state, cpus = line:match("^(%S+) (%S+) (%d+)")
  if user then
    local u = users[user] or { name = user, run = 0, pend = 0, run_cpus = 0, pend_cpus = 0 }
    users[user] = u
    if state == "R" then u.run = u.run + 1; u.run_cpus = u.run_cpus + tonumber(cpus)
    elseif state == "PD" then u.pend = u.pend + 1; u.pend_cpus = u.pend_cpus + tonumber(cpus) end
  end
end
local rows = {}
for _, u in pairs(users) do rows[#rows + 1] = u end
table.sort(rows, function(a, b) if a.run_cpus ~= b.run_cpus then return a.run_cpus > b.run_cpus end return a.name < b.name end)
print(string.format("%-14s %8s %10s %8s %10s", "USER", "RUNNING", "RUN_CPUS", "PENDING", "PEND_CPUS"))
for _, u in ipairs(rows) do
  print(string.format("%-14s %8d %10d %8d %10d", u.name, u.run, u.run_cpus, u.pend, u.pend_cpus))
end
```

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua queue-summary-by-user.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h` prints "alice R 64\nalice PD 128\nbob R 8\nalice R …" | exit 0; prints "alice                 2        128        1        128" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.

{% endraw %}
