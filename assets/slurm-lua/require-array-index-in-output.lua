--[[
  require-array-index-in-output.lua
  Require %a in array job output names

  Reject array jobs whose --output pattern has neither %a nor %j. All tasks
  would write to one file at the same time and the result is unreadable.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/require-array-index-in-output/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local EXAMPLE = "logs/%x-%A_%a.out"

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  local out = job_desc.std_out
  if job_desc.array_inx ~= nil and out ~= nil and not (out:find("%a", 1, true) or out:find("%j", 1, true) or out:find("%J", 1, true)) then
    return reject("Array jobs need %%a (task index) in --output, for example %s", EXAMPLE)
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
