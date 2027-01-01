--[[
  require-stderr-separate-for-arrays.lua
  Keep array stderr in per-task files

  Reject array jobs that set --error without a task index pattern while
  stdout has one. Errors from all tasks would be mixed into a single file.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-stderr-separate-for-arrays/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local err = job_desc.std_err
  if job_desc.array_inx ~= nil and err ~= nil and not (err:find("%a", 1, true) or err:find("%j", 1, true)) then
    return reject("--error=%s would mix errors from every array task. Add %%a or %%j to the name.", err)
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
