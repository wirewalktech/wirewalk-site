--[[
  warn-output-without-jobid.lua
  Warn when output file names lack the job id

  Remind users who set --output without %j that every run will overwrite the
  same file, which loses the log of the run they later need to debug.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-output-without-jobid/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  local out = job_desc.std_out
  if out ~= nil and job_desc.array_inx == nil and not (out:find("%j", 1, true) or out:find("%J", 1, true) or out:find("%A", 1, true)) then
    note("--output=%s has no %%j in it, so each run overwrites the previous log. Example: myjob-%%j.out", out)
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
