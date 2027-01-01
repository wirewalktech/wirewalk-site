--[[
  reject-tilde-in-output-path.lua
  Reject ~ in output paths

  Reject --output and --error values starting with ~. Slurm does not expand
  the tilde, so the job would create a directory literally named ~ in the
  working directory.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-tilde-in-output-path/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "", job_desc.std_in or "" }) do
    if path:sub(1, 1) == "~" then
      return reject("Slurm does not expand '~' in %s. Write the full path, for example /home/%s/...", path, job_desc.user_name or "you")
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
