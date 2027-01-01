--[[
  warn-unknown-filename-patterns.lua
  Warn about unknown % patterns in output names

  Flag percent codes in --output and --error that Slurm does not define.
  They are left in the file name as typed, which is rarely what the user
  wanted.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-unknown-filename-patterns/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local KNOWN = "AaJjNnstux%" -- pattern letters defined by sbatch

-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

local function check(job_desc, part_list, uid, job_rec)
  for _, path in ipairs({ job_desc.std_out or "", job_desc.std_err or "" }) do
    for code in path:gmatch("%%%d*(.)") do
      if not KNOWN:find(code, 1, true) then
        note("'%%%s' in %s is not a Slurm filename pattern. Valid ones include %%j, %%x, %%u, %%N, %%A and %%a.", code, path)
      end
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
