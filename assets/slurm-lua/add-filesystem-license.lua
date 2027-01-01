--[[
  add-filesystem-license.lua
  Add a filesystem license to every job

  Attach a pseudo-license for the scratch filesystem to every job. Setting
  that license count to zero then holds all new job starts during a storage
  outage without draining nodes.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/add-filesystem-license/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local FS_LICENSE = "scratch" -- define it in slurm.conf, e.g. Licenses=scratch:100000

local function check(job_desc, part_list, uid, job_rec)
  local have = job_desc.licenses
  if have == nil then
    job_desc.licenses = FS_LICENSE .. ":1"
  elseif not have:find(FS_LICENSE, 1, true) then
    job_desc.licenses = have .. "," .. FS_LICENSE .. ":1"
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
