--[[
  restrict-container-paths.lua
  Allow OCI container bundles only from approved paths

  Accept --container only when the bundle path is under an approved
  directory. Keeps container jobs on vetted images stored on a filesystem
  the compute nodes can read.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/restrict-container-paths/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED_PREFIXES = { "/apps/containers/", "/projects/" }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local bundle = job_desc.container
  if bundle == nil then return slurm.SUCCESS end
  for _, prefix in ipairs(ALLOWED_PREFIXES) do
    if bundle:sub(1, #prefix) == prefix and not bundle:find("..", 1, true) then return slurm.SUCCESS end
  end
  return reject("Container bundles must be under %s (got %s).", table.concat(ALLOWED_PREFIXES, " or "), bundle)
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
