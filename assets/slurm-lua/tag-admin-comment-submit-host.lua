--[[
  tag-admin-comment-submit-host.lua
  Record the submit host in the admin comment

  Store the submitting host and working directory in the job's admin
  comment, which is kept in accounting and cannot be edited by users. Useful
  when tracing where a workflow came from.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/tag-admin-comment-submit-host/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  local tag = string.format("from=%s dir=%s", job_desc.alloc_node or "?", job_desc.work_dir or "?")
  if job_desc.admin_comment == nil then
    job_desc.admin_comment = tag
  else
    job_desc.admin_comment = job_desc.admin_comment .. " " .. tag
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
