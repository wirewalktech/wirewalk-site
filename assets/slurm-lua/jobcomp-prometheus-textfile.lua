--[[
  jobcomp-prometheus-textfile.lua
  Export job completion counters for Prometheus

  Keep per-state job counters in memory and rewrite a node_exporter textfile
  at intervals. Gives Prometheus finished-job rates by state and partition
  without a separate exporter daemon.

  Slurm jobcomp/lua plugin script (runs in slurmctld when a job record is logged).
  Install as jobcomp.lua beside slurm.conf with JobCompType=jobcomp/lua.

  Field and option names checked against Slurm 26.11.2 source.
  Documentation and test cases: https://www.wirewalk.com/slurm-lua/jobcomp-prometheus-textfile/
  Wirewalk Advisory. Provided as is, without warranty. Try it on a test
  controller before production.
]]


-- Settings. Edit these for your site.
local PROM_FILE = "/var/lib/node_exporter/textfile/slurm_jobcomp.prom"
local WRITE_EVERY = 20 -- rewrite the file after this many finished jobs

-- Base job state as text. Values are the job_states enum in slurm.h; the
-- bits above 0xff are flags such as JOB_REQUEUE.
local STATE_NAMES = { [0] = "PENDING", [1] = "RUNNING", [2] = "SUSPENDED", [3] = "COMPLETED",
                      [4] = "CANCELLED", [5] = "FAILED", [6] = "TIMEOUT", [7] = "NODE_FAIL",
                      [8] = "PREEMPTED", [9] = "BOOT_FAIL", [10] = "DEADLINE", [11] = "OUT_OF_MEMORY" }
local function state_name(job_state)
  return STATE_NAMES[(job_state or 0) % 256] or "UNKNOWN"
end

local counters, since_write = {}, 0

function slurm_jobcomp_log_record(job_rec, event)
  if event ~= "job finish" then return slurm.SUCCESS end
  local key = string.format('state="%s",partition="%s"', state_name(job_rec.job_state), tostring(job_rec.partition))
  counters[key] = (counters[key] or 0) + 1
  since_write = since_write + 1
  if since_write < WRITE_EVERY then return slurm.SUCCESS end
  since_write = 0
  local fh = io.open(PROM_FILE .. ".tmp", "w")
  if fh == nil then return slurm.SUCCESS end
  fh:write("# HELP slurm_jobs_finished_total Jobs finished since jobcomp.lua was loaded.\n# TYPE slurm_jobs_finished_total counter\n")
  for labels, count in pairs(counters) do
    fh:write(string.format("slurm_jobs_finished_total{%s} %d\n", labels, count))
  end
  fh:close()
  os.rename(PROM_FILE .. ".tmp", PROM_FILE)
  return slurm.SUCCESS
end

return slurm.SUCCESS
