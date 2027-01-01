---
layout: script
title: "Report GPU nodes that are idle"
seo_title: "Report GPU nodes that are idle (Slurm admin utility)"
description: "List nodes that have GPUs and are currently idle, with their GPU type and count. Useful for pointing waiting users at free hardware, or for spotting GPUs..."
summary: "List nodes that have GPUs and are currently idle, with their GPU type and count. Useful for pointing waiting users at free hardware, or for spotting GPUs nobody can reach."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "idle-gpu-report.lua"
download: /assets/slurm-lua/idle-gpu-report.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua report gpu nodes that are idle", "slurm admin utilities", "idle gpu report"]
related:
  - { slug: user-time-limit-accuracy, title: "Report how well users estimate walltime" }
  - { slug: completing-jobs-report, title: "Find jobs stuck in the completing state" }
  - { slug: expand-hostlist, title: "Expand a Slurm hostlist expression in pure Lua" }
  - { slug: sbatch-script-lint, title: "Lint a batch script before submitting it" }
  - { slug: suspendprogram-ipmi-power-off, title: "SuspendProgram: power idle nodes off with IPMI" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download idle-gpu-report.lua](/assets/slurm-lua/idle-gpu-report.lua){: .download-link} 41 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  idle-gpu-report.lua
  Report GPU nodes that are idle

  List nodes that have GPUs and are currently idle, with their GPU type and
  count. Useful for pointing waiting users at free hardware, or for spotting
  GPUs nobody can reach.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/idle-gpu-report/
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

local seen = {}

local found = 0
for line in sh("sinfo -h -N -t idle -o '%N|%G|%P'"):gmatch("[^\n]+") do
  local node, gres, part = line:match("^([^|]*)|([^|]*)|(.*)$")
  local gpus = gres and gres:match("gpu:[^,]*")
  if gpus and not seen[node] then
    seen[node] = true
    print(string.format("%-12s %-20s %s", node, gpus:gsub("%(.*$", ""), part))
    found = found + 1
  end
end
print(string.format("%d idle GPU node(s)", found))
```

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua idle-gpu-report.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| `sinfo -h -N -t idle` prints "g01\|gpu:a100:4(S:0-1)\|gpu\ng01\|gpu:a100:4(S…" | exit 0; prints "g01          gpu:a100:4           gpu\n1 idle GPU node(s)" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 1 specific case, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- Runs anywhere the Slurm client commands work and a Lua interpreter is installed. It only reads; it changes nothing.
- Counts whole idle nodes only. A node with some GPUs in use shows as mixed and is not listed.

{% endraw %}
