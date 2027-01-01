---
layout: script
title: "Find jobs stuck in the completing state"
seo_title: "Find jobs stuck in the completing state (Slurm admin utility)"
description: "List jobs that have been in CG (completing) state longer than a few minutes, with their nodes."
summary: "List jobs that have been in CG (completing) state longer than a few minutes, with their nodes. A stuck epilog or an unreachable node is nearly always behind them."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "completing-jobs-report.lua"
download: /assets/slurm-lua/completing-jobs-report.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua find jobs stuck in the completing state", "slurm admin utilities", "completing jobs report"]
related:
  - { slug: expand-hostlist, title: "Expand a Slurm hostlist expression in pure Lua" }
  - { slug: sbatch-script-lint, title: "Lint a batch script before submitting it" }
  - { slug: slurm-conf-lint, title: "Check slurm.conf for common omissions" }
  - { slug: reservation-calendar, title: "Print upcoming reservations as a calendar" }
  - { slug: hold-jobs-for-listed-users, title: "Submit jobs from listed users in held state" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download completing-jobs-report.lua](/assets/slurm-lua/completing-jobs-report.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  completing-jobs-report.lua
  Find jobs stuck in the completing state

  List jobs that have been in CG (completing) state longer than a few
  minutes, with their nodes. A stuck epilog or an unreachable node is nearly
  always behind them.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/completing-jobs-report/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MIN_MINUTES = 10

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

local now, found = os.time(), 0
for line in sh("squeue -h -t CG -o '%i|%u|%e|%N'"):gmatch("[^\n]+") do
  local id, user, stamp, nodes = line:match("^([^|]*)|([^|]*)|([^|]*)|(.*)$")
  local y, mo, d, h, mi, s = (stamp or ""):match("(%d+)%-(%d+)%-(%d+)T(%d+):(%d+):(%d+)")
  if y then
    local minutes = (now - os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi), sec = tonumber(s) })) / 60
    if minutes >= MIN_MINUTES then
      print(string.format("job %s (%s) completing for %d min on %s", id, user, math.floor(minutes), nodes))
      found = found + 1
    end
  end
end
os.exit(found > 0 and 1 or 0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `MIN_MINUTES` | `10` |  |

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua completing-jobs-report.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `squeue -h -t CG` prints "77\|alice\|2027-01-01T15:00:00\|node017\n78\|bo…" | exit 1; prints "job 77 (alice) completing for 60 min on node017"; prints nothing containing "job 78" |
| `squeue -h -t CG` prints nothing | exit 0 |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.
- Exits 1 when it finds something, so it can be used directly as a monitoring check.

{% endraw %}
