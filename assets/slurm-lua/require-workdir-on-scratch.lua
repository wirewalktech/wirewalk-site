--[[
  require-workdir-on-scratch.lua
  Require jobs to run from scratch or project space

  Accept only jobs whose working directory is on one of the filesystems
  meant for job I/O. Keeps heavy output off home directories that are small,
  backed up and slow.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-workdir-on-scratch/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED = { "/scratch/", "/projects/" } -- filesystems intended for job I/O

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir
  if dir == nil then return slurm.SUCCESS end
  for _, prefix in ipairs(ALLOWED) do
    if dir:sub(1, #prefix) == prefix then return slurm.SUCCESS end
  end
  return reject("Run jobs from %s, not from %s.", table.concat(ALLOWED, " or "), dir)
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return slurm.SUCCESS
end

return slurm.SUCCESS
