--[[
  warn-late-sbatch-directives.lua
  Warn about #SBATCH lines after the first command

  Tell the user when #SBATCH lines appear below the first command. sbatch
  stops reading directives there, so those options are silently ignored.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/warn-late-sbatch-directives/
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
  local seen_command = false
  for line in script_lines(job_desc) do
    if line:match("^#SBATCH") then
      if seen_command then
        note("Ignored directive: '%s' comes after the first command. Move all #SBATCH lines to the top.", line)
        return slurm.SUCCESS
      end
    elseif line:match("%S") and not line:match("^%s*#") then
      seen_command = true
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
