--[[
  cap-output-path-length.lua
  Cap the length of output file paths

  Reject stdout and stderr paths longer than the filesystem allows once
  patterns are expanded, so the job does not fail at start with a
  path-too-long error.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/cap-output-path-length/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local MAX_PATH = 1000 -- leave room below PATH_MAX (4096) for pattern expansion

-- Tell the user why, then fail the request.
local function reject(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
  return slurm.ERROR
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "", job_desc.work_dir or "" }) do
    if #path > MAX_PATH then
      return reject("Path is %d characters long; keep paths under %d: %s...", #path, MAX_PATH, path:sub(1, 60))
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
