---
layout: script
title: "Unset proxy variables inside jobs"
seo_title: "Unset proxy variables inside jobs (Slurm TaskProlog)"
description: "Remove http_proxy and related variables from every task's environment on clusters where compute nodes reach the network directly and a login-node proxy..."
summary: "Remove http_proxy and related variables from every task's environment on clusters where compute nodes reach the network directly and a login-node proxy setting only breaks things."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskProlog in Lua"
code_language: lua
filename: "taskprolog-unset-proxy.lua"
download: /assets/slurm-lua/taskprolog-unset-proxy.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskprolog lua unset proxy variables inside jobs", "slurm task and srun prolog and epilog", "taskprolog unset proxy"]
related:
  - { slug: taskprolog-scratch-variable, title: "Export a SCRATCH variable for each job" }
  - { slug: taskprolog-print-binding, title: "Show each task's CPU binding in the job output" }
  - { slug: taskepilog-clean-task-files, title: "Remove per-task temporary files after each task" }
  - { slug: srunprolog-log-step, title: "Log each srun step launch on the submit host" }
  - { slug: reject-shell-variables-in-output-path, title: "Reject shell variables in #SBATCH output paths" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskprolog-unset-proxy.lua](/assets/slurm-lua/taskprolog-unset-proxy.lua){: .download-link} 25 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskprolog-unset-proxy.lua
  Unset proxy variables inside jobs

  Remove http_proxy and related variables from every task's environment on
  clusters where compute nodes reach the network directly and a login-node
  proxy setting only breaks things.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-unset-proxy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local VARS = { "http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ftp_proxy", "all_proxy" }

for _, name in ipairs(VARS) do
  if os.getenv(name) ~= nil then print("unset " .. name) end
end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `VARS` | `{ "http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",…` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskProlog=/etc/slurm/taskprolog-unset-proxy.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| http_proxy=http://p:3128, HTTPS_PROXY=http://p:3128 | exit 0; prints "unset http_proxy" |
| no job environment | exit 0; prints nothing containing "unset" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 2 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count.
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
