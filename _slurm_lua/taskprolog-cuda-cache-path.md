---
layout: script
title: "Move the CUDA and framework caches to scratch"
seo_title: "Move the CUDA and framework caches to scratch"
description: "For GPU tasks, export cache locations for the CUDA JIT, PyTorch and Hugging Face under the user's scratch space, keeping many gigabytes of cache out of..."
summary: "For GPU tasks, export cache locations for the CUDA JIT, PyTorch and Hugging Face under the user's scratch space, keeping many gigabytes of cache out of home directories."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: task-hooks
category_title: "Task and srun prolog and epilog"
kind_label: "Slurm TaskProlog in Lua"
code_language: lua
filename: "taskprolog-cuda-cache-path.lua"
download: /assets/slurm-lua/taskprolog-cuda-cache-path.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm taskprolog lua move the cuda and framework caches to scratch", "slurm task and srun prolog and epilog", "taskprolog cuda cache path"]
related:
  - { slug: taskprolog-job-banner, title: "Print a job banner at the top of the output" }
  - { slug: taskprolog-unset-proxy, title: "Unset proxy variables inside jobs" }
  - { slug: taskprolog-scratch-variable, title: "Export a SCRATCH variable for each job" }
  - { slug: taskprolog-print-binding, title: "Show each task's CPU binding in the job output" }
  - { slug: require-workdir-on-scratch, title: "Require jobs to run from scratch or project space" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download taskprolog-cuda-cache-path.lua](/assets/slurm-lua/taskprolog-cuda-cache-path.lua){: .download-link} 29 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  taskprolog-cuda-cache-path.lua
  Move the CUDA and framework caches to scratch

  For GPU tasks, export cache locations for the CUDA JIT, PyTorch and
  Hugging Face under the user's scratch space, keeping many gigabytes of
  cache out of home directories.

  Standalone Lua program for Slurm TaskProlog.
  It runs as the job user before every task; stdout lines of the form export NAME=value change the task environment.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/taskprolog-cuda-cache-path/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SCRATCH = "/scratch"
local CACHES = { CUDA_CACHE_PATH = "nv", TORCH_HOME = "torch", HF_HOME = "huggingface" }

local user = os.getenv("USER") or os.getenv("SLURM_JOB_USER")
if os.getenv("CUDA_VISIBLE_DEVICES") == nil or user == nil or not user:match("^[%w_%.%-]+$") then return end
local root = string.format("%s/%s/.cache", SCRATCH, user)
for name, sub in pairs(CACHES) do
  if os.getenv(name) == nil then print(string.format("export %s=%s/%s", name, root, sub)) end
end
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `SCRATCH` | `"/scratch"` |  |
| `CACHES` | `{ CUDA_CACHE_PATH = "nv", TORCH_HOME = "torch", HF_HOME = "…` |  |

## Install

1. Copy the script to all compute nodes, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
TaskProlog=/etc/slurm/taskprolog-cuda-cache-path.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| CUDA_VISIBLE_DEVICES=0, USER=alice | exit 0; prints "export HF_HOME=/scratch/alice/.cache/huggingface" |
| CUDA_VISIBLE_DEVICES=0, USER=alice, HF_HOME=/x | exit 0; prints nothing containing "HF_HOME" |
| USER=alice | exit 0; prints nothing containing "export" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- TaskProlog runs before every task of every step. Keep it to a few cheap lines; anything slow multiplies by the task count.
- Needs a Lua interpreter (5.1 or later) on every compute node.

{% endraw %}
