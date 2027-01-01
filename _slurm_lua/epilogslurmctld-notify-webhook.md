---
layout: script
title: "Post failed jobs to a chat webhook"
seo_title: "Post failed jobs to a chat webhook (Slurm EpilogSlurmctld)"
description: "Send a short message to a chat webhook when a job in a watched partition ends with a non-zero exit code."
summary: "Send a short message to a chat webhook when a job in a watched partition ends with a non-zero exit code. The request runs in the background with a timeout so the controller never waits."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: controller-hooks
category_title: "Controller prolog and epilog"
kind_label: "Slurm EpilogSlurmctld in Lua"
code_language: lua
filename: "epilogslurmctld-notify-webhook.lua"
download: /assets/slurm-lua/epilogslurmctld-notify-webhook.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm epilogslurmctld lua post failed jobs to a chat webhook", "slurm controller prolog and epilog", "epilogslurmctld notify webhook"]
related:
  - { slug: epilogslurmctld-archive-job-script, title: "Archive each batch script when the job ends" }
  - { slug: prologslurmctld-log-start, title: "Log every job start from the controller" }
  - { slug: prologslurmctld-create-shared-scratch, title: "Create a per-job directory on shared scratch" }
  - { slug: prologslurmctld-check-license-server, title: "Check the license server before starting licensed jobs" }
  - { slug: mailprog-webhook, title: "MailProg: send job notifications to a chat webhook" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It runs as SlurmUser on the controller after the job ends. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download epilogslurmctld-notify-webhook.lua](/assets/slurm-lua/epilogslurmctld-notify-webhook.lua){: .download-link} 44 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  epilogslurmctld-notify-webhook.lua
  Post failed jobs to a chat webhook

  Send a short message to a chat webhook when a job in a watched partition
  ends with a non-zero exit code. The request runs in the background with a
  timeout so the controller never waits.

  Standalone Lua program for Slurm EpilogSlurmctld.
  It runs as SlurmUser on the controller after the job ends.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/epilogslurmctld-notify-webhook/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local WEBHOOK_URL = "https://chat.example.org/hooks/REPLACE_ME"
local WATCHED = { gpu = true, long = true } -- partitions worth an alert

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local function env(name, default)
  local v = os.getenv(name)
  if v == nil or v == "" then return default end
  return v
end

local code = env("SLURM_JOB_EXIT_CODE2", "0:0")
if code == "0:0" or not WATCHED[env("SLURM_JOB_PARTITION", "")] then os.exit(0) end
local text = string.format("Job %s (%s, user %s) failed with exit code %s on %s", env("SLURM_JOB_ID", "?"),
                           env("SLURM_JOB_NAME", "?"), env("SLURM_JOB_USER", "?"), code, env("SLURM_JOB_NODELIST", "?"))
text = text:gsub("[^%w%s%.,:%(%)%[%]%-_]", "")
run(string.format("curl -m 5 -s -X POST -H 'Content-Type: application/json' -d '{\"text\":\"%s\"}' '%s' >/dev/null 2>&1 &", text, WEBHOOK_URL))
os.exit(0)
```

## Settings

Edit these at the top of the script.

| Setting | Default | Meaning |
|---|---|---|
| `WEBHOOK_URL` | `"https://chat.example.org/hooks/REPLACE_ME"` |  |
| `WATCHED` | `{ gpu = true, long = true }` | partitions worth an alert |

## Install

1. Copy the script to the controller, owned by root, mode 0755.
2. Make sure `lua` is installed there (`lua -v`).
3. Point slurm.conf at it and run `scontrol reconfigure`:

```
EpilogSlurmctld=/etc/slurm/epilogslurmctld-notify-webhook.lua
```

4. Run it once by hand with the environment a real call would have, and check the exit code, before trusting it with production nodes.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| SLURM_JOB_PARTITION=gpu, SLURM_JOB_EXIT_CODE2=1:0 | exit 0; runs `{"text":"Job 4242 (relax, user alice) failed with exit code 1:0 on node[001-0…` |
| SLURM_JOB_PARTITION=gpu, SLURM_JOB_EXIT_CODE2=0:0 | exit 0; does not run `curl` |
| SLURM_JOB_EXIT_CODE2=1:0 | exit 0; does not run `curl` |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- The webhook URL is a secret. Keep the script readable only by SlurmUser.
- Runs on the controller as SlurmUser for every job. Slow commands here delay job starts cluster-wide.
- Needs a Lua interpreter on the controller host.

{% endraw %}
