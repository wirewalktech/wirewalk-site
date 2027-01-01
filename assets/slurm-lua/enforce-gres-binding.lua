--[[
  enforce-gres-binding.lua
  Turn on --gres-flags=enforce-binding for GPU jobs

  Set the enforce-binding flag on GPU jobs so the CPUs they get sit on the
  same sockets as their GPUs. Avoids cross-socket host-to-device traffic
  that shows up as slow data loading.

  Slurm job_submit/lua plugin script.
  Install as job_submit.lua beside slurm.conf with JobSubmitPlugins=lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/enforce-gres-binding/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Portable bit test (works on Lua 5.1 through 5.4). bit is a power of two.
local function has_bit(value, bit)
  return math.floor(value / bit) % 2 == 1
end

local function set_bit(value, bit)
  if math.floor(value / bit) % 2 == 1 then return value end
  return value + bit
end

-- Count GPUs in one TRES string such as "gres/gpu:2" or "gres/gpu:a100:4,gres/tmp:1".
local function gpus_in(tres)
  local total = 0
  if tres == nil then return 0 end
  for item in string.gmatch(tres, "[^,]+") do
    if item:match("^gres/gpu") or item:match("^gpu") then
      total = total + (tonumber(item:match("[:=](%d+)$")) or 1)
    end
  end
  return total
end

-- GPUs requested per node, per job, per task or per socket, whichever the
-- user used. Returns 0 for a CPU-only job. The figure is per unit, not a
-- job total.
local function gpu_count(job_desc)
  return math.max(gpus_in(job_desc.tres_per_node), gpus_in(job_desc.tres_per_job),
                  gpus_in(job_desc.tres_per_task), gpus_in(job_desc.tres_per_socket))
end

local function check(job_desc, part_list, uid, job_rec)
  if gpu_count(job_desc) > 0 and not has_bit(job_desc.bitflags, slurm.GRES_DISABLE_BIND) then
    job_desc.bitflags = set_bit(job_desc.bitflags, slurm.GRES_ENFORCE_BIND)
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
