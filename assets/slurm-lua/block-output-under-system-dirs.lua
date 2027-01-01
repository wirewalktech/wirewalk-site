--[[
  block-output-under-system-dirs.lua
  Block job I/O paths under system directories

  Reject working directories and output paths under system locations such as
  /etc, /usr or /boot. Always a mistake, and on a misconfigured node
  potentially a damaging one.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/block-output-under-system-dirs/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local SYSTEM = { etc = true, usr = true, boot = true, bin = true, sbin = true, lib = true, lib64 = true, proc = true, sys = true }

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.work_dir or "", job_desc.std_out or "", job_desc.std_err or "" }) do
    local top = path:match("^/([^/]+)")
    if top and SYSTEM[top] then
      return reject("/%s is a system directory and cannot be used for job files (%s).", top, path)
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
