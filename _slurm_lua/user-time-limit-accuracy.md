---
layout: script
title: "Report how well users estimate walltime"
seo_title: "Report how well users estimate walltime (Slurm admin utility)"
description: "For each user, compare elapsed time with requested time over recently completed jobs and print the average percentage used."
summary: "For each user, compare elapsed time with requested time over recently completed jobs and print the average percentage used. Shows who would benefit most from tighter time limits."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "user-time-limit-accuracy.lua"
download: /assets/slurm-lua/user-time-limit-accuracy.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua report how well users estimate walltime", "slurm admin utilities", "user time limit accuracy"]
related:
  - { slug: completing-jobs-report, title: "Find jobs stuck in the completing state" }
  - { slug: expand-hostlist, title: "Expand a Slurm hostlist expression in pure Lua" }
  - { slug: sbatch-script-lint, title: "Lint a batch script before submitting it" }
  - { slug: slurm-conf-lint, title: "Check slurm.conf for common omissions" }
  - { slug: warn-long-time-limit, title: "Warn users about very long time limits" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download user-time-limit-accuracy.lua](/assets/slurm-lua/user-time-limit-accuracy.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  user-time-limit-accuracy.lua
  Report how well users estimate walltime

  For each user, compare elapsed time with requested time over recently
  completed jobs and print the average percentage used. Shows who would
  benefit most from tighter time limits.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/user-time-limit-accuracy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DAYS = 7
local MIN_JOBS = 2 -- ignore users with fewer completed jobs

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local users = {}
local cmd = string.format("sacct -a -X -n -P -S now-%ddays -s CD -o User,ElapsedRaw,TimelimitRaw", DAYS)
for line in sh(cmd):gmatch("[^\n]+") do
  local user, elapsed, limit = line:match("^([^|]+)|(%d+)|(%d+)$")
  if user and tonumber(limit) > 0 then
    local u = users[user] or { name = user, jobs = 0, elapsed = 0, limit = 0 }
    users[user] = u
    u.jobs, u.elapsed, u.limit = u.jobs + 1, u.elapsed + tonumber(elapsed), u.limit + tonumber(limit) * 60
  end
end
local rows = {}
for _, u in pairs(users) do if u.jobs >= MIN_JOBS then rows[#rows + 1] = u end end
table.sort(rows, function(a, b) return a.elapsed / a.limit < b.elapsed / b.limit end)
print(string.format("%-14s %6s %12s", "USER", "JOBS", "TIME_USED"))
for _, u in ipairs(rows) do print(string.format("%-14s %6d %11.0f%%", u.name, u.jobs, 100 * u.elapsed / u.limit)) end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `DAYS` | `7` |  |
| `MIN_JOBS` | `2` | ignore users with fewer completed jobs |

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua user-time-limit-accuracy.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `sacct -a -X` prints "alice\|360\|60\nalice\|360\|60\nbob\|3000\|60\nbo…" | exit 0; prints "alice               2          10%\nbob                 2          88%"; prints nothing containing "carol" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.
- Needs accounting (slurmdbd) and permission to see other users' jobs.

{% endraw %}
