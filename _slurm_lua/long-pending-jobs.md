---
layout: script
title: "Find jobs that have been pending for a long time"
seo_title: "Find jobs that have been pending for a long time"
description: "List jobs that have waited longer than a threshold, with their reason. Old pending jobs are usually asking for something that can never be satisfied and..."
summary: "List jobs that have waited longer than a threshold, with their reason. Old pending jobs are usually asking for something that can never be satisfied and nobody has told the user."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "long-pending-jobs.lua"
download: /assets/slurm-lua/long-pending-jobs.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua find jobs that have been pending for a long time", "slurm admin utilities", "long pending jobs"]
related:
  - { slug: partition-utilization, title: "Show CPU utilization per partition" }
  - { slug: idle-gpu-report, title: "Report GPU nodes that are idle" }
  - { slug: user-time-limit-accuracy, title: "Report how well users estimate walltime" }
  - { slug: completing-jobs-report, title: "Find jobs stuck in the completing state" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download long-pending-jobs.lua](/assets/slurm-lua/long-pending-jobs.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  long-pending-jobs.lua
  Find jobs that have been pending for a long time

  List jobs that have waited longer than a threshold, with their reason. Old
  pending jobs are usually asking for something that can never be satisfied
  and nobody has told the user.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/long-pending-jobs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_DAYS = 7

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, found = os.time(), 0
for line in sh("squeue -h -t PD -o '%i|%u|%V|%r|%P'"):gmatch("[^\n]+") do
  local id, user, stamp, reason, part = line:match("^([^|]*)|([^|]*)|([^|]*)|([^|]*)|(.*)$")
  local y, mo, d, h, mi = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+)")
  if y then
    local days = (now - os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi) })) / 86400
    if days >= MIN_DAYS then
      print(string.format("%-12s %-12s %-10s %5.1f days  %s", id, user, part, days, reason))
      found = found + 1
    end
  end
end
if found == 0 then print(string.format("No jobs pending longer than %d days.", MIN_DAYS)) end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MIN_DAYS` | `7` |  |

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua long-pending-jobs.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h` prints "900\|alice\|2026-12-20T16:00:00\|PartitionTime…" | exit 0; prints "900          alice        batch       12.0 days  PartitionTimeLimit"; prints nothing containing "901" |
| `squeue -h` prints nothing | exit 0; prints "No jobs pending longer than 7 days." |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.

{% endraw %}
