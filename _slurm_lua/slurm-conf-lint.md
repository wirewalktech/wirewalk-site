---
layout: script
title: "Check slurm.conf for common omissions"
seo_title: "Check slurm.conf for common omissions (Slurm admin utility)"
description: "Read slurm.conf and report settings that are commonly forgotten or left at risky defaults, such as missing health checks, no task plugin or unlimited job..."
summary: "Read slurm.conf and report settings that are commonly forgotten or left at risky defaults, such as missing health checks, no task plugin or unlimited job arrays."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "slurm-conf-lint.lua"
download: /assets/slurm-lua/slurm-conf-lint.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua check slurm.conf for common omissions", "slurm admin utilities", "slurm conf lint"]
related:
  - { slug: reservation-calendar, title: "Print upcoming reservations as a calendar" }
  - { slug: queue-summary-by-user, title: "Summarize the queue by user" }
  - { slug: pending-reasons-summary, title: "Count pending jobs by reason" }
  - { slug: drained-nodes-report, title: "List drained and down nodes with reason and age" }
  - { slug: cli-validate-partition-names, title: "Check partition names in the client" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download slurm-conf-lint.lua](/assets/slurm-lua/slurm-conf-lint.lua){: .download-link} 45 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  slurm-conf-lint.lua
  Check slurm.conf for common omissions

  Read slurm.conf and report settings that are commonly forgotten or left at
  risky defaults, such as missing health checks, no task plugin or unlimited
  job arrays.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/slurm-conf-lint/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local path = arg[1] or "/etc/slurm/slurm.conf"
local fh = io.open(path, "r")
if fh == nil then
  io.stderr:write("cannot read " .. path .. "\n")
  os.exit(2)
end
local conf = {}
for line in fh:lines() do
  local key, value = line:match("^%s*([%a_]+)%s*=%s*([^#]-)%s*$")
  if key then conf[key:lower()] = value end
end
fh:close()
local findings = {}
local function check(ok, text) if not ok then findings[#findings + 1] = text end end
check(conf.healthcheckprogram ~= nil, "HealthCheckProgram is not set: bad nodes keep accepting jobs")
check((conf.taskplugin or ""):find("cgroup", 1, true) ~= nil, "TaskPlugin has no task/cgroup: jobs are not confined to their cores")
check((conf.proctracktype or ""):find("cgroup", 1, true) ~= nil, "ProctrackType is not proctrack/cgroup: stray processes can escape job cleanup")
check(conf.jobacctgathertype ~= nil and conf.jobacctgathertype ~= "jobacct_gather/none", "JobAcctGatherType is none: no per-job usage data")
check(conf.returntoservice ~= nil, "ReturnToService is not set: nodes stay down after every reboot until resumed by hand")
check((conf.selecttypeparameters or ""):find("Memory", 1, true) ~= nil, "SelectTypeParameters does not track Memory: memory is not a scheduled resource")
check(conf.accountingstorageenforce ~= nil, "AccountingStorageEnforce is not set: limits and associations are not enforced")
check(conf.epilog ~= nil, "No Epilog: nothing cleans up after jobs")
check(tonumber(conf.maxarraysize or "1001") <= 100001, "MaxArraySize is very large: one user can create enormous arrays")
for _, text in ipairs(findings) do print("WARN  " .. text) end
print(string.format("%d finding(s) in %s", #findings, path))
os.exit(#findings > 0 and 1 or 0)
```

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua slurm-conf-lint.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: /etc/slurm/slurm.conf; /etc/slurm/slurm.conf contains "ClusterName=hpc1\nTaskPlugin=task/affinity,…" | exit 1; prints "WARN  HealthCheckProgram is not set"; prints nothing containing "TaskPlugin has no" |
| arguments: /nope | exit 2; stderr has "cannot read /nope" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The checks are opinions that fit most clusters, not rules. Included files are not followed.

{% endraw %}
