--[[
  bb-stage-in-copy.lua
  Stage input data in before a job starts

  Copy input data named in '#BB_LUA stage_in SRC DST' lines to fast storage
  before the job starts. Jobs queue while the copy runs and begin with their
  data already in place.

  Slurm burst_buffer/lua plugin script.
  Install as burst_buffer.lua beside slurm.conf with BurstBufferType=burst_buffer/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/bb-stage-in-copy/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local ALLOWED_PREFIXES = { "/projects/", "/fast/bb/" } -- source and destination must start with one of these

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
  local fh = io.open(job_script, "r")
  if fh == nil then return slurm.ERROR, "cannot read job script" end
  for line in fh:lines() do
    local src, dst = line:match("^#BB_LUA%s+stage_in%s+(%S+)%s+(%S+)")
    if src ~= nil then
      if not (allowed(src) and allowed(dst)) then
        fh:close()
        return slurm.ERROR, "stage_in paths must be under an approved directory"
      end
      if not run(string.format("rsync -a -- '%s' '%s'", src, dst)) then
        fh:close()
        return slurm.ERROR, "stage_in failed for " .. src
      end
    end
  end
  fh:close()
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
