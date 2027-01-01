--[[
  restrict-shebang-interpreters.lua
  Allow only approved script interpreters

  Accept batch scripts only when their shebang names an approved
  interpreter. Stops scripts pointing at interpreters in home directories
  that do not exist on compute nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-shebang-interpreters/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED = { bash = true, sh = true, zsh = true, python = true, perl = true, Rscript = true }
local ALLOWED_NAMES = "bash, sh, zsh, python, perl, Rscript"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  local first = job_desc.script:match("^#!%s*([^\n]*)") or ""
  local prog, arg = first:match("^(%S+)%s*(%S*)")
  if prog == "/usr/bin/env" then prog = arg end
  local base = (prog or ""):match("([^/]+)$") or ""
  base = base:gsub("[%d%.]+$", "")
  if not ALLOWED[base] then
    return reject("Interpreter '%s' is not supported for batch scripts. Use one of: %s.", first, ALLOWED_NAMES)
  end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
