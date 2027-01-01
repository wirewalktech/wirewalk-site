---
layout: script
title: "Show CPU utilization per partition"
seo_title: "Show CPU utilization per partition (Slurm admin utility)"
description: "Print allocated, idle and unavailable CPUs for each partition with a percentage and a small bar. A quick capacity view for a terminal or a message-of-the-day."
summary: "Print allocated, idle and unavailable CPUs for each partition with a percentage and a small bar. A quick capacity view for a terminal or a message-of-the-day."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "partition-utilization.lua"
download: /assets/slurm-lua/partition-utilization.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua show cpu utilization per partition", "slurm admin utilities", "partition utilization"]
related:
  - { slug: idle-gpu-report, title: "Report GPU nodes that are idle" }
  - { slug: user-time-limit-accuracy, title: "Report how well users estimate walltime" }
  - { slug: completing-jobs-report, title: "Find jobs stuck in the completing state" }
  - { slug: expand-hostlist, title: "Expand a Slurm hostlist expression in pure Lua" }
  - { slug: default-time-limit-by-partition, title: "Set a default time limit per partition" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download partition-utilization.lua](/assets/slurm-lua/partition-utilization.lua){: .download-link} 39 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  partition-utilization.lua
  Show CPU utilization per partition

  Print allocated, idle and unavailable CPUs for each partition with a
  percentage and a small bar. A quick capacity view for a terminal or a
  message-of-the-day.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/partition-utilization/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BAR_WIDTH = 20

-- Run a command and return its output with the trailing newline removed.
local function sh(cmd)
  local fh = io.popen(cmd .. " 2>/dev/null")
  if fh == nil then return "" end
  local out = fh:read("*a") or ""
  fh:close()
  return (out:gsub("%s+$", ""))
end

print(string.format("%-12s %8s %8s %8s %6s", "PARTITION", "ALLOC", "IDLE", "OTHER", "USED"))
for line in sh("sinfo -h -o '%R %C'"):gmatch("[^\n]+") do
  local part, alloc, idle, other, total = line:match("^(%S+) (%d+)/(%d+)/(%d+)/(%d+)")
  if part and tonumber(total) > 0 then
    local used = tonumber(alloc) / tonumber(total)
    print(string.format("%-12s %8s %8s %8s %5.0f%% %s", part, alloc, idle, other, used * 100, string.rep("#", math.floor(used * BAR_WIDTH + 0.5))))
  end
end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `BAR_WIDTH` | `20` |  |

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua partition-utilization.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `sinfo -h` prints "batch 3072/1024/0/4096\ngpu 100/900/24/1024" | exit 0; prints "batch            3072     1024        0    75% ###############" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.

{% endraw %}
