--[[
  block-workdir-prefixes.lua
  Block jobs started from forbidden directories

  Reject jobs whose working directory is under a path that compute nodes do
  not share or must not write to, such as /tmp or /root on the login node.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-workdir-prefixes/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FORBIDDEN = { "/tmp", "/root", "/var/tmp", "/dev/shm" }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir or ""
  for _, prefix in ipairs(FORBIDDEN) do
    if dir == prefix or dir:sub(1, #prefix + 1) == prefix .. "/" then
      return reject("Jobs cannot run from %s. cd to your project or scratch directory and resubmit.", dir)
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
