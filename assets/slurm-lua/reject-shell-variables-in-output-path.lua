--[[
  reject-shell-variables-in-output-path.lua
  Reject shell variables in #SBATCH output paths

  Reject output paths containing a dollar sign. Shell variables are not
  expanded in #SBATCH lines, so --output=$HOME/x.log creates a file with a
  literal $HOME in its name.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/reject-shell-variables-in-output-path/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "" }) do
    if path:find("$", 1, true) then
      return reject("'%s' contains a shell variable, which Slurm will not expand. Use patterns such as %%j (job id), %%x (job name) and %%u (user).", path)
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
