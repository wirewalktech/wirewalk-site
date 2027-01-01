--[[
  warn-home-mismatch.lua
  Warn when HOME does not match the submitting user

  Flag batch jobs whose HOME variable points at another user's home
  directory, the usual sign of a submission made through su or sudo without
  a clean environment.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-home-mismatch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env, user = job_desc.environment, job_desc.user_name
  if env == nil or user == nil or env.HOME == nil then return slurm.SUCCESS end
  local owner = env.HOME:match("^/home/([^/]+)")
  if owner and owner ~= user then
    note("HOME is %s but the job runs as %s. Submit from a clean login shell (su - %s) to avoid permission errors.", env.HOME, user, user)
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
