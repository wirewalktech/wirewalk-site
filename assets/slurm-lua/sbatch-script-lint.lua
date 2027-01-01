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
