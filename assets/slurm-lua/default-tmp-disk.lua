--[[
  default-tmp-disk.lua
  Set a default --tmp local disk request

  Give every job a small default --tmp so the scheduler avoids nodes whose
  local disk is nearly full or missing. Jobs that set their own value are
  left alone.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/default-tmp-disk/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local DEFAULT_TMP_MB = 1024 -- MB of local scratch every job should be able to count on

local function check(job_desc, part_list, uid, job_rec)
  if job_desc.pn_min_tmp_disk == slurm.NO_VAL then
    job_desc.pn_min_tmp_disk = DEFAULT_TMP_MB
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
