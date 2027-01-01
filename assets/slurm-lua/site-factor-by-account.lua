--[[
  site-factor-by-account.lua
  Set the site priority factor by account

  Set the site factor of the multifactor priority plugin from a table of
  accounts. A supported way to give paying or time-critical projects a fixed
  priority bump.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/site-factor-by-account/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FACTOR = { physics = 2000, ["ai-lab"] = 500 } -- account -> site factor

local function check(job_desc, part_list, uid, job_rec)
  local account = job_desc.account or job_desc.default_account or ""
  if FACTOR[account] then job_desc.site_factor = FACTOR[account] end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
