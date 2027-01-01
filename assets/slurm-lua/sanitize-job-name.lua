--[[
  sanitize-job-name.lua
  Replace awkward characters in job names

  Replace spaces, quotes and shell metacharacters in job names with
  underscores, so names are safe in file patterns (%x), CSV exports and
  monitoring queries.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/sanitize-job-name/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local name = job_desc.name
  if name == nil then return slurm.SUCCESS end
  local clean = name:gsub("[^%w%._%-%+=:@]", "_")
  if clean ~= name then job_desc.name = clean end
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  return check(job_desc, part_list, modify_uid, job_rec)
end

return slurm.SUCCESS
