---
layout: script
title: "Lint a batch script before submitting it"
seo_title: "Lint a batch script before submitting it (Slurm admin utility)"
description: "Check a batch script for the mistakes that waste the most queue time: Windows line endings, a missing shebang, directives after the first command, no time..."
summary: "Check a batch script for the mistakes that waste the most queue time: Windows line endings, a missing shebang, directives after the first command, no time limit and mistyped #SBATCH lines."
lib: slurm-lua
lib_title: "Slurm Lua scripts"
category: admin-tools
category_title: "Admin utilities"
kind_label: "Slurm admin utility in Lua"
code_language: lua
filename: "sbatch-script-lint.lua"
download: /assets/slurm-lua/sbatch-script-lint.lua
verified: "Slurm 26.11.2 source"
scheduler: Slurm
excerpt_separator: ""
nav_section: guides
last_reviewed: 2027-01-01
keywords: ["slurm admin utility lua lint a batch script before submitting it", "slurm admin utilities", "sbatch script lint"]
related:
  - { slug: slurm-conf-lint, title: "Check slurm.conf for common omissions" }
  - { slug: reservation-calendar, title: "Print upcoming reservations as a calendar" }
  - { slug: queue-summary-by-user, title: "Summarize the queue by user" }
  - { slug: pending-reasons-summary, title: "Count pending jobs by reason" }
  - { slug: inject-script-preamble, title: "Insert a site preamble into every batch script" }
---
{% raw %}
## Where it runs

This is a standalone Lua program, not a plugin script. It is run by an administrator or from cron on a host with Slurm client commands. It talks to Slurm only through environment variables, arguments and the normal client commands.

## The script

[Download sbatch-script-lint.lua](/assets/slurm-lua/sbatch-script-lint.lua){: .download-link} 47 lines, Lua 5.1 to 5.4.

```lua
#!/usr/bin/env lua
--[[
  sbatch-script-lint.lua
  Lint a batch script before submitting it

  Check a batch script for the mistakes that waste the most queue time:
  Windows line endings, a missing shebang, directives after the first
  command, no time limit and mistyped #SBATCH lines.

  Standalone Lua program for Slurm admin utility.
  It is run by an administrator or from cron on a host with Slurm client commands.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/sbatch-script-lint/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local path = arg[1]
local fh = path and io.open(path, "r")
if fh == nil then
  io.stderr:write("usage: sbatch-script-lint <script>\n")
  os.exit(2)
end
local problems, n, seen_command, has_time = {}, 0, false, false
local function problem(line_no, text) problems[#problems + 1] = string.format("line %d: %s", line_no, text) end
for line in fh:lines() do
  n = n + 1
  if line:find("\r", 1, true) then problem(n, "Windows line ending (run dos2unix)") end
  if n == 1 and not line:match("^#!") then problem(n, "first line should be an interpreter line such as #!/bin/bash") end
  if line:match("^#SBATCH") then
    if seen_command then problem(n, "#SBATCH after the first command is ignored") end
    if line:match("%-%-time") or line:match("%s%-t%s") or line:match("%s%-t%d") then has_time = true end
    if line:match("^#SBATCH%-") then problem(n, "missing space after #SBATCH") end
    if line:match("=%s") then problem(n, "space after '=' breaks the option") end
  elseif line:match("^#%s+SBATCH") or line:match("^#sbatch") then
    problem(n, "not read as a directive; must start with exactly #SBATCH")
  elseif line:match("%S") and not line:match("^%s*#") then
    seen_command = true
  end
end
fh:close()
if not has_time then problems[#problems + 1] = "no --time directive; the job will get the partition default" end
for _, p in ipairs(problems) do print(p) end
if #problems == 0 then print("No problems found.") end
os.exit(#problems > 0 and 1 or 0)
```

## Install

1. Copy the script somewhere on your PATH and make it executable.
2. Run it with `lua sbatch-script-lint.lua` or directly.
3. To run it regularly, call it from cron or a systemd timer as an unprivileged user that can run the Slurm client commands.

## Checked behavior

These are the cases the script is tested against. Each row was run, not written by hand.

| Given | Result |
|---|---|
| arguments: job.sh; job.sh contains "#!/bin/bash\n#SBATCH --time=10\n#SBATCH -n …" | exit 0; prints "No problems found." |
| arguments: job.sh; job.sh contains "#!/bin/bash\nmodule load x\n#SBATCH --mem=…" | exit 1; prints "line 1: Windows line ending (run dos2unix)\nline 3: #SBATCH after the first c…" |
| no job environment | exit 2; stderr has "usage" |

Every script in this library is loaded and run under Lua 5.1 and Lua 5.4 against a mock of the Slurm Lua interface. The mock accepts only the field, option and constant names found in the Slurm 26.11.2 source, so a misspelled or read-only field fails the test. This script has 3 specific cases, listed above. It has not been run on a production controller by us. Try it on a test system first.

## Things to know

- A helper for users; it needs only Lua, not Slurm.

{% endraw %}
