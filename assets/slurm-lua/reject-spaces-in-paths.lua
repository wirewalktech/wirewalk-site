--[[
  reject-spaces-in-paths.lua
  Reject working directories with spaces

  Reject jobs whose working directory or output path contains spaces. Many
  HPC build systems and launch wrappers break on them in ways that are
  painful to track down.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-spaces-in-paths/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for label, path in pairs({ ["working directory"] = job_desc.work_dir, ["--output"] = job_desc.std_out, ["--error"] = job_desc.std_err }) do
    if path ~= nil and path:find(" ", 1, true) then
      return reject("The %s contains a space ('%s'). Rename it; spaces break many HPC tools.", label, path)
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
