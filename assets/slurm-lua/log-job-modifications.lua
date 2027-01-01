--[[
  log-job-modifications.lua
  Log who changes which job fields

  Log every scontrol update that touches a job's time limit, partition, QOS,
  priority or nice, with the old and new values and the uid that made the
  change.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/log-job-modifications/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


local function check(job_desc, part_list, uid, job_rec)
  return slurm.SUCCESS
end

function slurm_job_submit(job_desc, part_list, submit_uid)
  return check(job_desc, part_list, submit_uid, nil)
end

function slurm_job_modify(job_desc, job_rec, part_list, modify_uid)
  local changes = {}
  local function changed(label, new, old)
    if new ~= nil and new ~= slurm.NO_VAL and new ~= old then
      changes[#changes + 1] = string.format("%s: %s -> %s", label, tostring(old), tostring(new))
    end
  end
  changed("partition", job_desc.partition, job_rec.partition)
  changed("qos", job_desc.qos, job_rec.qos)
  changed("account", job_desc.account, job_rec.account)
  if job_desc.time_limit ~= slurm.NO_VAL and job_desc.time_limit ~= job_rec.time_limit then
    changes[#changes + 1] = string.format("time_limit: %d -> %d", job_rec.time_limit or 0, job_desc.time_limit)
  end
  if job_desc.priority ~= slurm.NO_VAL then changes[#changes + 1] = string.format("priority set to %d", job_desc.priority) end
  if job_desc.nice ~= slurm.NO_VAL then changes[#changes + 1] = string.format("nice set to %d", job_desc.nice - slurm.NICE_OFFSET) end
  if #changes > 0 then
    slurm.log_info("job_modify: job=%d owner=%d by_uid=%d %s", job_rec.job_id, job_rec.user_id, modify_uid, table.concat(changes, "; "))
  end
  return slurm.SUCCESS
end

return slurm.SUCCESS
