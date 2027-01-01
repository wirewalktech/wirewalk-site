---
layout: script
title: "Expand a Slurm hostlist expression in pure Lua"
seo_title: "Expand a Slurm hostlist expression in pure Lua"
description: "Expand hostlist expressions such as node[001-003,007],gpu[1-2] into one name per line without calling scontrol. A small building block for other Lua tools."
summary: "Expand hostlist expressions such as node[001-003,007],gpu[1-2] into one name per line without calling scontrol. A small building block for other Lua tools."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "expand-hostlist.lua"
download: /assets/slurm-lua/expand-hostlist.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua expand a slurm hostlist expression in pure lua", "slurm admin utilities", "expand hostlist"]
related:
  - { slug: sbatch-script-lint, title: "Lint a batch script before submitting it" }
  - { slug: slurm-conf-lint, title: "Check slurm.conf for common omissions" }
  - { slug: reservation-calendar, title: "Print upcoming reservations as a calendar" }
  - { slug: queue-summary-by-user, title: "Summarize the queue by user" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download expand-hostlist.lua](/assets/slurm-lua/expand-hostlist.lua){: .download-link} 51 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  expand-hostlist.lua
  Expand a Slurm hostlist expression in pure Lua

  Expand hostlist expressions such as node[001-003,007],gpu[1-2] into one
  name per line without calling scontrol. A small building block for other
  Lua tools.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/expand-hostlist/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function expand(expr)
  local names = {}
  local depth, start = 0, 1
  local parts = {}
  for i = 1, #expr do
    local c = expr:sub(i, i)
    if c == "[" then depth = depth + 1 elseif c == "]" then depth = depth - 1
    elseif c == "," and depth == 0 then parts[#parts + 1] = expr:sub(start, i - 1); start = i + 1 end
  end
  parts[#parts + 1] = expr:sub(start)
  for _, part in ipairs(parts) do
    local prefix, ranges, suffix = part:match("^([^%[]*)%[([^%]]+)%](.*)$")
    if not prefix then
      if part ~= "" then names[#names + 1] = part end
    else
      for range in ranges:gmatch("[^,]+") do
        local lo, hi = range:match("^(%d+)%-(%d+)$")
        if not lo then lo, hi = range, range end
        for n = tonumber(lo), tonumber(hi) do
          names[#names + 1] = prefix .. string.format("%0" .. #lo .. "d", n) .. suffix
        end
      end
    end
  end
  return names
end

if arg[1] == nil then
  io.stderr:write("usage: expand-hostlist 'node[001-003,007],gpu[1-2]'\n")
  os.exit(2)
end
for _, name in ipairs(expand(arg[1])) do print(name) end
```

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua expand-hostlist.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: node[001-003,007],gpu[1-2],login | exit 0; prints "node001\nnode002\nnode003\nnode007\ngpu1\ngpu2\nlogin" |
| arguments: n[08-10]-ib | exit 0; prints "n08-ib\nn09-ib\nn10-ib" |
| no job environment | exit 2; stderr has "usage" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Handles one bracket group per name. Multi-dimensional expressions such as r[1-2]n[1-4] are not expanded.

{% endraw %}
