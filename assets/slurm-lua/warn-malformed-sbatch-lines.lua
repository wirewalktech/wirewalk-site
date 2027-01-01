--[[
  warn-malformed-sbatch-lines.lua
  Warn about mistyped #SBATCH directive lines

  Spot lines that were clearly meant as directives but will be treated as
  comments, such as '# SBATCH', '#sbatch' or '#SBATCH--time', and tell the
  user which line to fix.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-malformed-sbatch-lines/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Message shown to the submitting user; the job is still accepted.
local function note(fmt, ...)
  slurm.log_user("%s", string.format(fmt, ...))
end

-- sbatch jobs carry a script; salloc and srun allocations do not.
local function is_batch(job_desc)
  return job_desc.script ~= nil and job_desc.script ~= ""
end

-- Iterate over the lines of the batch script.
local function script_lines(job_desc)
  return string.gmatch(job_desc.script or "", "[^\r\n]+")
end

local function check(job_desc, part_list, uid, job_rec)
  if not is_batch(job_desc) then return slurm.SUCCESS end
  for line in script_lines(job_desc) do
    local bad = line:match("^#%s+SBATCH%s") or line:match("^#[Ss]batch%s") or line:match("^#sBATCH") or
                line:match("^#SBATCH%-") or line:match("^##SBATCH%s+%-")
    if bad then
      note("This line is not read as a directive: '%s'. It must start with exactly '#SBATCH ' followed by the option.", line)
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
