--[[
  bb-log-all-stages.lua
  Log every burst buffer stage with its arguments

  A skeleton burst_buffer.lua that implements every required function, logs
  each call with its arguments and returns success. The starting point for
  writing or debugging your own.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-log-all-stages/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


function slurm_bb_job_process(job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_job_process", table.concat({ tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_pools()
  slurm.log_info("%s: %s", "slurm_bb_pools", table.concat({  }, " "))
  return slurm.SUCCESS, '{"pools":[{"id":"test","quantity":100,"granularity":1}]}'
end

function slurm_bb_job_teardown(job_id, job_script, hurry, uid, gid)
  slurm.log_info("%s: %s", "slurm_bb_job_teardown", table.concat({ tostring(job_id), tostring(job_script), tostring(hurry), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_setup(job_id, uid, gid, pool, bb_size, job_script, job_info)
  slurm.log_info("%s: %s", "slurm_bb_setup", table.concat({ tostring(job_id), tostring(uid), tostring(gid), tostring(pool), tostring(bb_size), tostring(job_script) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_data_in(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_data_in", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_test_data_in(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_test_data_in", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_real_size(job_id, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_real_size", table.concat({ tostring(job_id), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_paths(job_id, job_script, path_file, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_paths", table.concat({ tostring(job_id), tostring(job_script), tostring(path_file), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_pre_run(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_pre_run", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_post_run(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_post_run", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_data_out(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_data_out", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_test_data_out(job_id, job_script, uid, gid, job_info)
  slurm.log_info("%s: %s", "slurm_bb_test_data_out", table.concat({ tostring(job_id), tostring(job_script), tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS
end

function slurm_bb_get_status(uid, gid, ...)
  slurm.log_info("%s: %s", "slurm_bb_get_status", table.concat({ tostring(uid), tostring(gid) }, " "))
  return slurm.SUCCESS, "ok\n"
end

return slurm.SUCCESS
