--[[
  bb-validate-directives.lua
  Validate #BB_LUA directives at submit time

  Check the burst buffer lines in a job script when it is submitted and
  reject unknown verbs or missing arguments with a readable message, before
  the job ever queues.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-validate-directives/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local VERBS = { create = 0, stage_in = 2, stage_out = 2 } -- directive -> number of required arguments

function slurm_bb_job_process(job_script, uid, gid, job_info)
  local fh = io.open(job_script, "r")
  if fh == nil then return slurm.ERROR, "cannot read job script" end
  for line in fh:lines() do
    local verb, rest = line:match("^#BB_LUA%s+(%S+)%s*(.*)$")
    if verb ~= nil then
      local need = VERBS[verb]
      if need == nil then
        fh:close()
        return slurm.ERROR, string.format("Unknown burst buffer directive '%s'. Valid: create, stage_in, stage_out.", verb)
      end
      local count = 0
      for _ in rest:gmatch("%S+") do count = count + 1 end
      if count < need then
        fh:close()
        return slurm.ERROR, string.format("'#BB_LUA %s' needs %d argument(s).", verb, need)
      end
    end
  end
  fh:close()
  return slurm.SUCCESS
end

function slurm_bb_pools()
  return slurm.SUCCESS, '{"pools":[{"id":"scratch","quantity":1000,"granularity":1}]}'
end

function slurm_bb_job_teardown(job_id, job_script, hurry, uid, gid)
  return slurm.SUCCESS
end

function slurm_bb_setup(job_id, uid, gid, pool, bb_size, job_script, job_info)
  return slurm.SUCCESS
end

function slurm_bb_data_in(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_test_data_in(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_real_size(job_id, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_paths(job_id, job_script, path_file, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_pre_run(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_post_run(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_data_out(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_test_data_out(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_get_status(uid, gid, ...)
  return slurm.SUCCESS, "ok\n"
end

return slurm.SUCCESS
