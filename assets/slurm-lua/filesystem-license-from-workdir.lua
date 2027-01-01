--[[
  filesystem-license-from-workdir.lua
  Add a filesystem license based on the work directory

  Attach a pseudo-license for whichever filesystem the job runs from. During
  an outage of one filesystem, only the jobs that use it are held back.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/filesystem-license-from-workdir/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local BY_PREFIX = { ["/scratch/"] = "fs_scratch", ["/projects/"] = "fs_projects" } -- path prefix -> license

local function check(job_desc, part_list, uid, job_rec)
  local dir = job_desc.work_dir or ""
  for prefix, license in pairs(BY_PREFIX) do
    if dir:sub(1, #prefix) == prefix and not (job_desc.licenses or ""):find(license, 1, true) then
      if job_desc.licenses == nil then job_desc.licenses = license .. ":1"
      else job_desc.licenses = job_desc.licenses .. "," .. license .. ":1" end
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
