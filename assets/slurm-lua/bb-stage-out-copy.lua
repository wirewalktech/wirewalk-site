--[[
  bb-stage-out-copy.lua
  Stage results out after a job ends

  Copy results from fast storage back to project space after the job
  finishes, driven by '#BB_LUA stage_out SRC DST' lines. The compute nodes
  are released while the copy runs.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-stage-out-copy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED_PREFIXES = { "/projects/", "/fast/bb/" }

-- Run a command; true when it exits 0 (handles Lua 5.1 and 5.2+ conventions).
local function run(cmd)
  local a, _, c = os.execute(cmd)
  if a == true or a == 0 then return true end
  if type(a) == "number" then return false end
  return c == 0
end

local function allowed(path)
  if path:find("'", 1, true) or path:find("..", 1, true) then return false end
  for _, prefix in ipairs(ALLOWED_PREFIXES) do
    if path:sub(1, #prefix) == prefix then return true end
  end
  return false
end

function slurm_bb_job_process(job_script, uid, gid, job_info)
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
  local fh = io.open(job_script, "r")
  if fh == nil then return slurm.ERROR, "cannot read job script" end
  local failed = nil
  for line in fh:lines() do
    local src, dst = line:match("^#BB_LUA%s+stage_out%s+(%S+)%s+(%S+)")
    if src ~= nil and allowed(src) and allowed(dst) then
      if not run(string.format("rsync -a -- '%s' '%s'", src, dst)) then failed = src end
    end
  end
  fh:close()
  if failed then return slurm.ERROR, "stage_out failed for " .. failed end
  return slurm.SUCCESS
end

function slurm_bb_test_data_out(job_id, job_script, uid, gid, job_info)
  return slurm.SUCCESS
end

function slurm_bb_get_status(uid, gid, ...)
  return slurm.SUCCESS, "ok\n"
end

return slurm.SUCCESS
