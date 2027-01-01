--[[
  warn-secrets-in-environment.lua
  Warn about credentials in the submission environment

  Warn when well-known credential variables are present in the environment
  of a batch job. They are copied into the controller's job state, where
  they outlive the shell that set them.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-secrets-in-environment/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SENSITIVE = { "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "HF_TOKEN", "WANDB_API_KEY", "OPENAI_API_KEY" }

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local env = job_desc.environment
  if env == nil then return slurm.SUCCESS end
  for _, name in ipairs(SENSITIVE) do
    if env[name] ~= nil and env[name] ~= "" then
      note("%s is set in your environment and was copied into this job. Prefer reading credentials from a protected file inside the job.", name)
    end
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
