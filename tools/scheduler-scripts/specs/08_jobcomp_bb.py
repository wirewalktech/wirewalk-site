T0 = 1798819200
REC = dict(job_id=4242, user_id=1000, user_name="alice", account="physics", partition="batch", qos="normal",
           name="relax", job_state=3, submit_time=T0 - 7200, start_time=T0 - 3600, end_time=T0, time_limit=120,
           total_cpus=64, total_nodes=2, nodes="node[001-002]", exit_code=0, derived_ec=0, restart_cnt=0,
           tres_fmt_alloc_str="cpu=64,mem=128G,node=2,billing=64", work_dir="/scratch/alice/r1", state_reason="None")


def rec(**kw):
    d = dict(REC)
    d.update(kw)
    return d


NEW = ["jobcomp/lua ships with recent Slurm releases (it is in the 26.11 source these scripts were checked against). Confirm your version has the plugin before planning around it.",
       "The script runs inside slurmctld for every finished job. Keep it fast and write only to local disk."]

JC("jobcomp-text-log", "Write a one-line text record per finished job", "jobcomp",
   """Append a readable one-line record for each finished job to a local file: id, user, account,
   partition, state, elapsed time, CPUs and node list. A scriptable replacement for jobcomp/filetxt.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   append_line(LOG_FILE, string.format("%s JobId=%d User=%s Account=%s Partition=%s State=%s Elapsed=%d CPUs=%d Nodes=%s Name=%s",
                                       os.date("%Y-%m-%dT%H:%M:%S", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                       tostring(job_rec.account), tostring(job_rec.partition), state_name(job_rec.job_state),
                                       elapsed_of(job_rec), job_rec.total_cpus or 0, tostring(job_rec.nodes), tostring(job_rec.name)))
   """,
   cfg='LOG_FILE = "/var/log/slurm/jobcomp.log"',
   tests=[dict(d=rec(), wrote={"/var/log/slurm/jobcomp.log": "JobId=4242 User=alice Account=physics Partition=batch State=COMPLETED Elapsed=3600 CPUs=64 Nodes=node[001-002] Name=relax"}),
          dict(d=rec(), event="job start", nwrote=["/var/log/slurm/jobcomp.log"])],
   caveats=NEW)

JC("jobcomp-jsonl", "Write finished jobs as JSON lines", "jobcomp",
   """Append one JSON object per finished job to a local file for a log shipper such as Filebeat or
   Vector to pick up. No database or broker connection from inside the controller.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   append_line(LOG_FILE, string.format(
     '{"job_id":%d,"user":%s,"account":%s,"partition":%s,"qos":%s,"state":%s,"submit":%d,"start":%d,"end":%d,"elapsed":%d,"cpus":%d,"nodes":%d,"exit_code":%d,"tres":%s}',
     job_rec.job_id, jstr(job_rec.user_name), jstr(job_rec.account), jstr(job_rec.partition), jstr(job_rec.qos),
     jstr(state_name(job_rec.job_state)), job_rec.submit_time or 0, job_rec.start_time or 0, job_rec.end_time or 0,
     elapsed_of(job_rec), job_rec.total_cpus or 0, job_rec.total_nodes or 0, math.floor((job_rec.exit_code or 0) / 256),
     jstr(job_rec.tres_fmt_alloc_str)))
   """,
   cfg='LOG_FILE = "/var/log/slurm/jobcomp.jsonl"',
   tests=[dict(d=rec(), wrote={"/var/log/slurm/jobcomp.jsonl": '{"job_id":4242,"user":"alice","account":"physics","partition":"batch","qos":"normal","state":"COMPLETED","submit":1798812000,"start":1798815600,"end":1798819200,"elapsed":3600,"cpus":64,"nodes":2,"exit_code":0,"tres":"cpu=64,mem=128G,node=2,billing=64"}'}),
          dict(d=rec(name='a"b', exit_code=256, job_state=5), wrote={"/var/log/slurm/jobcomp.jsonl": '"state":"FAILED"'})],
   caveats=NEW)

JC("jobcomp-csv", "Write finished jobs to a CSV file", "jobcomp",
   """Append a CSV row per finished job, with a header when the file is new. Opens directly in a
   spreadsheet for sites that want usage numbers without running slurmdbd.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local fh = io.open(CSV_FILE, "r")
   if fh == nil then
     append_line(CSV_FILE, "job_id,user,account,partition,state,submit,start,end,elapsed_s,cpus,nodes,gpus")
   else
     fh:close()
   end
   append_line(CSV_FILE, string.format("%d,%s,%s,%s,%s,%d,%d,%d,%d,%d,%d,%d", job_rec.job_id, tostring(job_rec.user_name),
                                       tostring(job_rec.account), tostring(job_rec.partition), state_name(job_rec.job_state),
                                       job_rec.submit_time or 0, job_rec.start_time or 0, job_rec.end_time or 0, elapsed_of(job_rec),
                                       job_rec.total_cpus or 0, job_rec.total_nodes or 0, gpus_allocated(job_rec.tres_fmt_alloc_str)))
   """,
   cfg='CSV_FILE = "/var/log/slurm/jobs.csv"',
   tests=[dict(d=rec(tres_fmt_alloc_str="cpu=8,gres/gpu=2"), wrote={"/var/log/slurm/jobs.csv": "job_id,user,account,partition,state,submit,start,end,elapsed_s,cpus,nodes,gpus\n4242,alice,physics,batch,COMPLETED,1798812000,1798815600,1798819200,3600,64,2,2"})],
   caveats=NEW)

JC("jobcomp-failed-jobs-log", "Log only jobs that did not complete cleanly", "jobcomp",
   """Record failed, timed out, out-of-memory and node-failure jobs in their own file with the exit
   code and reason. The list support staff actually read each morning.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local state = state_name(job_rec.job_state)
   if state == "COMPLETED" or (state == "CANCELLED" and not LOG_CANCELLED) then return slurm.SUCCESS end
   local code = job_rec.exit_code or 0
   append_line(LOG_FILE, string.format("%s job=%d user=%s state=%s exit=%d signal=%d reason=%s nodes=%s dir=%s",
                                       os.date("%Y-%m-%d %H:%M", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name), state,
                                       math.floor(code / 256), code % 128, tostring(job_rec.state_reason), tostring(job_rec.nodes), tostring(job_rec.work_dir)))
   """,
   cfg="""
   LOG_FILE = "/var/log/slurm/failed_jobs.log"
   LOG_CANCELLED = false -- user cancellations are usually not interesting
   """,
   tests=[dict(d=rec(job_state=5, exit_code=512), wrote={"/var/log/slurm/failed_jobs.log": "job=4242 user=alice state=FAILED exit=2 signal=0"}),
          dict(d=rec(), nwrote=["/var/log/slurm/failed_jobs.log"]), dict(d=rec(job_state=4), nwrote=["/var/log/slurm/failed_jobs.log"])],
   caveats=NEW)

JC("jobcomp-oom-log", "Keep a list of out-of-memory jobs", "jobcomp",
   """Append every job that ended in OUT_OF_MEMORY to a file with its memory allocation, so repeat
   offenders and under-sized defaults stand out.""",
   """
   if event == "job finish" and state_name(job_rec.job_state) == "OUT_OF_MEMORY" then
     append_line(LOG_FILE, string.format("%s job=%d user=%s account=%s mem=%s partition=%s",
                                         os.date("%Y-%m-%d %H:%M", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                         tostring(job_rec.account), (job_rec.tres_fmt_alloc_str or ""):match("mem=([^,]+)") or "?", tostring(job_rec.partition)))
   end
   """,
   cfg='LOG_FILE = "/var/log/slurm/oom_jobs.log"',
   tests=[dict(d=rec(job_state=11), wrote={"/var/log/slurm/oom_jobs.log": "job=4242 user=alice account=physics mem=128G partition=batch"}),
          dict(d=rec(), nwrote=["/var/log/slurm/oom_jobs.log"])],
   caveats=NEW)

JC("jobcomp-timeout-report", "Log jobs killed at their time limit", "jobcomp",
   """Record each job that hit its time limit, with the limit it had. Users who time out repeatedly
   at the same limit need a checkpointing conversation, not more walltime.""",
   """
   if event == "job finish" and state_name(job_rec.job_state) == "TIMEOUT" then
     append_line(LOG_FILE, string.format("%s job=%d user=%s limit_min=%d name=%s",
                                         os.date("%Y-%m-%d", job_rec.end_time), job_rec.job_id, tostring(job_rec.user_name),
                                         job_rec.time_limit or 0, tostring(job_rec.name)))
   end
   """,
   cfg='LOG_FILE = "/var/log/slurm/timeouts.log"',
   tests=[dict(d=rec(job_state=6), wrote={"/var/log/slurm/timeouts.log": "job=4242 user=alice limit_min=120 name=relax"}),
          dict(d=rec(), nwrote=["/var/log/slurm/timeouts.log"])],
   caveats=NEW)

JC("jobcomp-short-job-detector", "Detect floods of very short jobs", "jobcomp",
   """Count jobs per user that ran for less than a minute and log a warning at each multiple of a
   threshold. Thousands of few-second jobs cost more in scheduling than in compute.""",
   """
   if event ~= "job finish" or (job_rec.start_time or 0) <= 0 then return slurm.SUCCESS end
   if elapsed_of(job_rec) >= SHORT_SECONDS then return slurm.SUCCESS end
   local user = tostring(job_rec.user_name)
   short[user] = (short[user] or 0) + 1
   if short[user] % WARN_EVERY == 0 then
     slurm.log_info("jobcomp: user %s has run %d jobs shorter than %d s since the script was loaded; suggest batching them", user, short[user], SHORT_SECONDS)
   end
   """,
   cfg="""
   SHORT_SECONDS = 60
   WARN_EVERY = 500
   """,
   pre="local short = {} -- user -> count",
   tests=[dict(d=rec(end_time=T0 - 3590), calls=500, msg="user alice has run 500 jobs shorter than 60 s"), dict(d=rec(), calls=500)],
   caveats=NEW)

JC("jobcomp-node-fail-tracker", "Track which nodes failed under jobs", "jobcomp",
   """Append the node list of every job that ended in NODE_FAIL or BOOT_FAIL to a file. Nodes that
   show up repeatedly are the ones to pull for hardware checks.""",
   """
   local state = state_name(job_rec.job_state)
   if event == "job finish" and (state == "NODE_FAIL" or state == "BOOT_FAIL") then
     append_line(LOG_FILE, string.format("%s %s job=%d nodes=%s", os.date("%Y-%m-%d %H:%M", job_rec.end_time), state,
                                         job_rec.job_id, tostring(job_rec.nodes)))
   end
   """,
   cfg='LOG_FILE = "/var/log/slurm/node_failures.log"',
   tests=[dict(d=rec(job_state=7), wrote={"/var/log/slurm/node_failures.log": "NODE_FAIL job=4242 nodes=node[001-002]"}),
          dict(d=rec(), nwrote=["/var/log/slurm/node_failures.log"])],
   caveats=NEW)

JC("jobcomp-gpu-hours-ledger", "Keep a GPU-hours ledger by account", "jobcomp",
   """Append GPU-hours for each finished GPU job to a ledger file, keyed by account and user. A
   simple feed for chargeback when full accounting reports are more than you need.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local gpus = gpus_allocated(job_rec.tres_fmt_alloc_str)
   if gpus == 0 or elapsed_of(job_rec) == 0 then return slurm.SUCCESS end
   append_line(LEDGER, string.format("%s,%s,%s,%d,%d,%.3f", os.date("%Y-%m-%d", job_rec.end_time), tostring(job_rec.account),
                                     tostring(job_rec.user_name), job_rec.job_id, gpus, gpus * elapsed_of(job_rec) / 3600))
   """,
   cfg='LEDGER = "/var/log/slurm/gpu_hours.csv" -- date,account,user,job,gpus,gpu_hours',
   tests=[dict(d=rec(tres_fmt_alloc_str="cpu=16,mem=64G,node=1,gres/gpu=4"), wrote={"/var/log/slurm/gpu_hours.csv": "2027-01-01,physics,alice,4242,4,4.000"}),
          dict(d=rec(), nwrote=["/var/log/slurm/gpu_hours.csv"])],
   caveats=NEW)

JC("jobcomp-core-hours-daily", "Write core-hours per account to daily files", "jobcomp",
   """Append core-hours for each finished job to a file named for the day, one line per job. Daily
   files are easy to sum, rotate and hand to a finance team.""",
   """
   if event ~= "job finish" or elapsed_of(job_rec) == 0 then return slurm.SUCCESS end
   local path = string.format("%s/core-hours-%s.csv", DIRECTORY, os.date("%Y-%m-%d", job_rec.end_time))
   append_line(path, string.format("%s,%s,%d,%.2f", tostring(job_rec.account), tostring(job_rec.user_name), job_rec.job_id,
                                   (job_rec.total_cpus or 0) * elapsed_of(job_rec) / 3600))
   """,
   cfg='DIRECTORY = "/var/log/slurm/usage"',
   tests=[dict(d=rec(), wrote={"/var/log/slurm/usage/core-hours-2027-01-01.csv": "physics,alice,4242,64.00"})],
   caveats=NEW)

JC("jobcomp-walltime-accuracy", "Log how much of the time limit each job used", "jobcomp",
   """Log jobs that used only a small fraction of their requested walltime. Over-requested limits
   are the main thing that makes backfill scheduling worse than it needs to be.""",
   """
   if event ~= "job finish" or state_name(job_rec.job_state) ~= "COMPLETED" then return slurm.SUCCESS end
   local limit = job_rec.time_limit or 0
   if limit <= 0 or limit >= slurm.NO_VAL or limit < MIN_LIMIT_MINUTES then return slurm.SUCCESS end
   local used = elapsed_of(job_rec) / (limit * 60)
   if used < LOW_FRACTION then
     append_line(LOG_FILE, string.format("%s user=%s job=%d requested_min=%d used_pct=%d", os.date("%Y-%m-%d", job_rec.end_time),
                                         tostring(job_rec.user_name), job_rec.job_id, limit, math.floor(used * 100)))
   end
   """,
   cfg="""
   LOG_FILE = "/var/log/slurm/overrequested_time.log"
   LOW_FRACTION = 0.1 -- log jobs that used less than this share of the limit
   MIN_LIMIT_MINUTES = 120 -- ignore short requests
   """,
   tests=[dict(d=rec(time_limit=2880), wrote={"/var/log/slurm/overrequested_time.log": "user=alice job=4242 requested_min=2880 used_pct=2"}),
          dict(d=rec(time_limit=120), nwrote=["/var/log/slurm/overrequested_time.log"])],
   caveats=NEW)

JC("jobcomp-tag-admin-comment", "Add wait and run time to the admin comment", "jobcomp",
   """Write queue wait and run time into each finished job's admin comment, where it is stored with
   the accounting record and shows up in sacct without any extra tooling.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local wait = 0
   if (job_rec.start_time or 0) > 0 then wait = job_rec.start_time - (job_rec.submit_time or job_rec.start_time) end
   local tag = string.format("wait_s=%d run_s=%d", wait, elapsed_of(job_rec))
   if job_rec.admin_comment ~= nil and job_rec.admin_comment ~= "" then tag = job_rec.admin_comment .. " " .. tag end
   job_rec.admin_comment = tag
   """,
   tests=[dict(d=rec(), out={"admin_comment": "wait_s=3600 run_s=3600"}), dict(d=rec(admin_comment="policy=1"), out={"admin_comment": "policy=1 wait_s=3600 run_s=3600"})],
   caveats=NEW + ["admin_comment is the one job field a jobcomp.lua script may set. Everything else in the job record is read-only."])

JC("jobcomp-queue-wait-log", "Log queue wait time per job", "jobcomp",
   """Append queue wait time for every started job, with partition and QOS. The raw material for
   answering whether waits really got worse this month.""",
   """
   if event ~= "job finish" or (job_rec.start_time or 0) <= 0 then return slurm.SUCCESS end
   append_line(LOG_FILE, string.format("%d,%s,%s,%s,%d,%d", job_rec.start_time, tostring(job_rec.partition), tostring(job_rec.qos),
                                       tostring(job_rec.account), job_rec.total_cpus or 0, job_rec.start_time - (job_rec.submit_time or job_rec.start_time)))
   """,
   cfg='LOG_FILE = "/var/log/slurm/queue_wait.csv" -- start_epoch,partition,qos,account,cpus,wait_seconds',
   tests=[dict(d=rec(), wrote={"/var/log/slurm/queue_wait.csv": "1798815600,batch,normal,physics,64,3600"}),
          dict(d=rec(start_time=0, job_state=4), nwrote=["/var/log/slurm/queue_wait.csv"])],
   caveats=NEW)

JC("jobcomp-spool-failure-notices", "Spool failed-job notices for an external mailer", "jobcomp",
   """Drop a small file per failed job into a spool directory for a separate service to turn into a
   ticket, chat message or email. Notification work stays out of the controller.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local state = state_name(job_rec.job_state)
   if not NOTIFY[state] then return slurm.SUCCESS end
   local fh = io.open(string.format("%s/%d.notice", SPOOL, job_rec.job_id), "w")
   if fh == nil then
     slurm.log_error("jobcomp: cannot write to %s", SPOOL)
     return slurm.SUCCESS
   end
   fh:write(string.format("job_id=%d\\nuser=%s\\nstate=%s\\nname=%s\\nwork_dir=%s\\nstdout=%s\\n", job_rec.job_id, tostring(job_rec.user_name),
                          state, tostring(job_rec.name), tostring(job_rec.work_dir), tostring(job_rec.std_out)))
   fh:close()
   """,
   cfg="""
   SPOOL = "/var/spool/slurm/notices"
   NOTIFY = { FAILED = true, TIMEOUT = true, OUT_OF_MEMORY = true, NODE_FAIL = true }
   """,
   tests=[dict(d=rec(job_state=11), wrote={"/var/spool/slurm/notices/4242.notice": "state=OUT_OF_MEMORY"}),
          dict(d=rec(), nwrote=["/var/spool/slurm/notices/4242.notice"])],
   caveats=NEW)

JC("jobcomp-requeue-counter", "Flag jobs that keep getting requeued", "jobcomp",
   """Log a warning when a job finishes a run with a high restart count. A job on its tenth requeue
   is usually crashing a node each time or being preempted in a loop.""",
   """
   if event == "job finish" and (job_rec.restart_cnt or 0) >= MAX_RESTARTS then
     slurm.log_info("jobcomp: job %d (user %s) has restarted %d times; last nodes %s", job_rec.job_id,
                    tostring(job_rec.user_name), job_rec.restart_cnt, tostring(job_rec.nodes))
   end
   """,
   cfg="MAX_RESTARTS = 5",
   tests=[dict(d=rec(restart_cnt=7), msg="job 4242 (user alice) has restarted 7 times"), dict(d=rec())],
   caveats=NEW)

JC("jobcomp-prometheus-textfile", "Export job completion counters for Prometheus", "jobcomp",
   """Keep per-state job counters in memory and rewrite a node_exporter textfile at intervals. Gives
   Prometheus finished-job rates by state and partition without a separate exporter daemon.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local key = string.format('state="%s",partition="%s"', state_name(job_rec.job_state), tostring(job_rec.partition))
   counters[key] = (counters[key] or 0) + 1
   since_write = since_write + 1
   if since_write < WRITE_EVERY then return slurm.SUCCESS end
   since_write = 0
   local fh = io.open(PROM_FILE .. ".tmp", "w")
   if fh == nil then return slurm.SUCCESS end
   fh:write("# HELP slurm_jobs_finished_total Jobs finished since jobcomp.lua was loaded.\\n# TYPE slurm_jobs_finished_total counter\\n")
   for labels, count in pairs(counters) do
     fh:write(string.format("slurm_jobs_finished_total{%s} %d\\n", labels, count))
   end
   fh:close()
   os.rename(PROM_FILE .. ".tmp", PROM_FILE)
   """,
   cfg="""
   PROM_FILE = "/var/lib/node_exporter/textfile/slurm_jobcomp.prom"
   WRITE_EVERY = 20 -- rewrite the file after this many finished jobs
   """,
   pre="local counters, since_write = {}, 0",
   tests=[dict(d=rec(), calls=20, wrote={"/var/lib/node_exporter/textfile/slurm_jobcomp.prom.tmp": 'slurm_jobs_finished_total{state="COMPLETED",partition="batch"} 20'},
               ran=["os.rename /var/lib/node_exporter/textfile/slurm_jobcomp.prom.tmp /var/lib/node_exporter/textfile/slurm_jobcomp.prom"]),
          dict(d=rec(), calls=3)],
   caveats=NEW + ["Counters restart from zero when slurmctld restarts, which Prometheus handles as a counter reset."])

JC("jobcomp-user-failure-streak", "Warn about users with a streak of failed jobs", "jobcomp",
   """Track consecutive failures per user in memory and log once when a streak reaches a threshold.
   Ten failures in a row usually means a broken script being resubmitted in a loop.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local user, state = tostring(job_rec.user_name), state_name(job_rec.job_state)
   if state == "COMPLETED" then
     streak[user] = 0
   elseif state == "FAILED" or state == "OUT_OF_MEMORY" or state == "TIMEOUT" then
     streak[user] = (streak[user] or 0) + 1
     if streak[user] == STREAK then
       slurm.log_info("jobcomp: %d jobs in a row have failed for user %s (latest job %d, state %s)", STREAK, user, job_rec.job_id, state)
     end
   end
   """,
   cfg="STREAK = 10",
   pre="local streak = {} -- user -> consecutive failures",
   tests=[dict(d=rec(job_state=5), calls=10, msg="10 jobs in a row have failed for user alice"), dict(d=rec(job_state=5), calls=3), dict(d=rec(), calls=10)],
   caveats=NEW)

JC("jobcomp-large-job-log", "Log the completion of large jobs", "jobcomp",
   """Write a log line whenever a job above a node or GPU threshold finishes, with its state and
   run time. Operators see how the big runs ended without querying accounting.""",
   """
   if event ~= "job finish" then return slurm.SUCCESS end
   local gpus = gpus_allocated(job_rec.tres_fmt_alloc_str)
   if (job_rec.total_nodes or 0) >= BIG_NODES or gpus >= BIG_GPUS then
     slurm.log_info("jobcomp: large job %d user=%s nodes=%d gpus=%d state=%s elapsed_min=%d", job_rec.job_id, tostring(job_rec.user_name),
                    job_rec.total_nodes or 0, gpus, state_name(job_rec.job_state), math.floor(elapsed_of(job_rec) / 60))
   end
   """,
   cfg="""
   BIG_NODES = 32
   BIG_GPUS = 8
   """,
   tests=[dict(d=rec(total_nodes=64), msg="large job 4242 user=alice nodes=64 gpus=0 state=COMPLETED elapsed_min=60"), dict(d=rec())],
   caveats=NEW)

JC("jobcomp-start-events", "Log job start events", "jobcomp",
   """Log a line when each job starts, using the optional job start event. Useful for live
   dashboards that need to know what just began, not only what ended.""",
   """
   if event == "job start" then
     append_line(LOG_FILE, string.format("%s START job=%d user=%s partition=%s nodes=%s cpus=%d", os.date("%Y-%m-%dT%H:%M:%S", job_rec.start_time),
                                         job_rec.job_id, tostring(job_rec.user_name), tostring(job_rec.partition), tostring(job_rec.nodes), job_rec.total_cpus or 0))
   end
   """,
   cfg='LOG_FILE = "/var/log/slurm/job_events.log"',
   tests=[dict(d=rec(), event="job start", wrote={"/var/log/slurm/job_events.log": "START job=4242 user=alice partition=batch nodes=node[001-002] cpus=64"}),
          dict(d=rec(), nwrote=["/var/log/slurm/job_events.log"])],
   caveats=NEW + ["Start events are delivered only with JobCompParams=enable_job_start."])

JC("jobcomp-hold-release-audit", "Audit job hold and release events", "jobcomp",
   """Record every hold and release with the job's owner and the state reason, giving an audit trail
   of who is holding what and why.""",
   """
   if event == "job hold" or event == "job release" then
     append_line(LOG_FILE, string.format("%s %s job=%d user=%s reason=%s priority=%d", os.date("%Y-%m-%dT%H:%M:%S"), event:upper():gsub(" ", "_"),
                                         job_rec.job_id, tostring(job_rec.user_name), tostring(job_rec.state_reason), job_rec.priority or 0))
   end
   """,
   cfg='LOG_FILE = "/var/log/slurm/hold_audit.log"',
   tests=[dict(d=rec(state_reason="JobHeldAdmin", priority=0), event="job hold", wrote={"/var/log/slurm/hold_audit.log": "JOB_HOLD job=4242 user=alice reason=JobHeldAdmin priority=0"}),
          dict(d=rec(), nwrote=["/var/log/slurm/hold_audit.log"])],
   caveats=NEW + ["Hold and release events need JobCompParams=enable_job_hold,enable_job_release."])

# ------------------------------------------------------------ burst buffer
BBN = ["burst_buffer/lua functions run on the controller as SlurmUser, not on compute nodes and not as the job owner. Paths must be reachable and writable from there.",
       "slurmctld waits for most of these functions. Long copies belong in data_in and data_out, which run asynchronously."]
JI = {"job_id": 55, "user_id": 1000, "user_name": "alice", "account": "physics", "partition": "batch", "nodes": "node[001-002]", "work_dir": "/scratch/alice"}

BB("bb-per-job-scratch", "Per-job directory on a fast shared filesystem", "burst-buffer",
   """Create a private directory for each job on a fast shared filesystem when the job asks for it
   with a #BB_LUA line, export its path to the job, and remove it when the job is torn down.""",
   funcs={
       "slurm_bb_setup": """
       local path = string.format("%s/%s", ROOT, job_id)
       if not safe_id(tostring(job_id)) then return slurm.ERROR, "bad job id" end
       if not run(string.format("mkdir -p -m 0700 %s", path)) then return slurm.ERROR, "cannot create " .. path end
       return slurm.SUCCESS""",
       "slurm_bb_paths": """
       local fh = io.open(path_file, "w")
       if fh == nil then return slurm.ERROR, "cannot write " .. tostring(path_file) end
       fh:write(string.format("BB_SCRATCH=%s/%s\\n", ROOT, job_id))
       fh:close()
       return slurm.SUCCESS""",
       "slurm_bb_job_teardown": """
       if not safe_id(tostring(job_id)) then return slurm.ERROR, "bad job id" end
       run(string.format("rm -rf --one-file-system %s/%s", ROOT, job_id))
       return slurm.SUCCESS""",
   },
   cfg='ROOT = "/fast/bb" -- directory on the fast filesystem, writable by SlurmUser',
   tests=[dict(fn="slurm_bb_setup", args=["55", "1000", "1000", "scratch", "100", "/tmp/script", JI], rc="OK", ran=["mkdir -p -m 0700 /fast/bb/55"]),
          dict(fn="slurm_bb_paths", args=["55", "/tmp/script", "/tmp/paths", "1000", "1000", JI], rc="OK", wrote={"/tmp/paths": "BB_SCRATCH=/fast/bb/55"}),
          dict(fn="slurm_bb_job_teardown", args=["55", "/tmp/script", "false", "1000", "1000"], rc="OK", ran=["rm -rf --one-file-system /fast/bb/55"]),
          dict(fn="slurm_bb_job_teardown", args=["55; rm -rf /", "/tmp/script", "false", "1000", "1000"], rc="ERROR", nran=["rm -rf"])],
   caveats=BBN + ["The directory is created by SlurmUser. Hand ownership to the job user with a setuid helper or an ACL; a plain chown needs root."])

BB("bb-validate-directives", "Validate #BB_LUA directives at submit time", "burst-buffer",
   """Check the burst buffer lines in a job script when it is submitted and reject unknown verbs or
   missing arguments with a readable message, before the job ever queues.""",
   funcs={
       "slurm_bb_job_process": """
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
       return slurm.SUCCESS""",
   },
   cfg="VERBS = { create = 0, stage_in = 2, stage_out = 2 } -- directive -> number of required arguments",
   tests=[dict(fn="slurm_bb_job_process", args=["/tmp/s", "1000", "1000", JI], rc="OK", files={"/tmp/s": "#!/bin/bash\n#BB_LUA stage_in /projects/d /fast\n./run\n"}),
          dict(fn="slurm_bb_job_process", args=["/tmp/s", "1000", "1000", JI], rc="ERROR", ret="Unknown burst buffer directive 'stagein'", files={"/tmp/s": "#!/bin/bash\n#BB_LUA stagein a b\n"}),
          dict(fn="slurm_bb_job_process", args=["/tmp/s", "1000", "1000", JI], rc="ERROR", ret="needs 2 argument", files={"/tmp/s": "#BB_LUA stage_out /fast\n"})],
   caveats=BBN)

BB("bb-stage-in-copy", "Stage input data in before a job starts", "burst-buffer",
   """Copy input data named in '#BB_LUA stage_in SRC DST' lines to fast storage before the job
   starts. Jobs queue while the copy runs and begin with their data already in place.""",
   funcs={
       "slurm_bb_data_in": """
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
       return slurm.SUCCESS""",
   },
   cfg='ALLOWED_PREFIXES = { "/projects/", "/fast/bb/" } -- source and destination must start with one of these',
   pre="""
   local function allowed(path)
     if path:find("'", 1, true) or path:find("..", 1, true) then return false end
     for _, prefix in ipairs(ALLOWED_PREFIXES) do
       if path:sub(1, #prefix) == prefix then return true end
     end
     return false
   end""",
   tests=[dict(fn="slurm_bb_data_in", args=["55", "/tmp/s", "1000", "1000", JI], rc="OK", ran=["rsync -a -- '/projects/p1/in' '/fast/bb/55/'"], files={"/tmp/s": "#BB_LUA stage_in /projects/p1/in /fast/bb/55/\n"}),
          dict(fn="slurm_bb_data_in", args=["55", "/tmp/s", "1000", "1000", JI], rc="ERROR", nran=["rsync"], files={"/tmp/s": "#BB_LUA stage_in /etc/shadow /fast/bb/55/\n"}),
          dict(fn="slurm_bb_data_in", args=["55", "/tmp/s", "1000", "1000", JI], rc="ERROR", ret="stage_in failed", exec={"rsync": 23}, files={"/tmp/s": "#BB_LUA stage_in /projects/a /fast/bb/55/\n"})],
   caveats=BBN + ["The copy runs as SlurmUser, so it can read anything SlurmUser can. The prefix check is the only thing between a user and other people's data; keep it tight."])

BB("bb-stage-out-copy", "Stage results out after a job ends", "burst-buffer",
   """Copy results from fast storage back to project space after the job finishes, driven by
   '#BB_LUA stage_out SRC DST' lines. The compute nodes are released while the copy runs.""",
   funcs={
       "slurm_bb_data_out": """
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
       return slurm.SUCCESS""",
   },
   cfg='ALLOWED_PREFIXES = { "/projects/", "/fast/bb/" }',
   pre="""
   local function allowed(path)
     if path:find("'", 1, true) or path:find("..", 1, true) then return false end
     for _, prefix in ipairs(ALLOWED_PREFIXES) do
       if path:sub(1, #prefix) == prefix then return true end
     end
     return false
   end""",
   tests=[dict(fn="slurm_bb_data_out", args=["55", "/tmp/s", "1000", "1000", JI], rc="OK", ran=["rsync -a -- '/fast/bb/55/out' '/projects/p1/results/'"], files={"/tmp/s": "#BB_LUA stage_out /fast/bb/55/out /projects/p1/results/\n"}),
          dict(fn="slurm_bb_data_out", args=["55", "/tmp/s", "1000", "1000", JI], rc="ERROR", exec={"rsync": 1}, files={"/tmp/s": "#BB_LUA stage_out /fast/bb/55/out /projects/p1/\n"})],
   caveats=BBN + ["A failed stage-out leaves the job in a stage-out failure state until an administrator clears it. That is deliberate: the data is still on the fast tier."])

BB("bb-pools-from-df", "Report burst buffer pool size from df", "burst-buffer",
   """Build the pool description Slurm asks for from the real free space of the fast filesystem,
   instead of a hard-coded number that drifts away from reality.""",
   funcs={
       "slurm_bb_pools": """
       local total_kb = tonumber(sh(string.format("df -Pk %s | awk 'NR==2 {print $2}'", MOUNT))) or 0
       local total_gb = math.floor(total_kb / 1024 / 1024)
       return slurm.SUCCESS, string.format('{"pools":[{"id":"%s","quantity":%d,"granularity":%d}]}', POOL_NAME, total_gb, GRANULARITY_GB)""",
   },
   cfg="""
   MOUNT = "/fast" -- filesystem backing the pool
   POOL_NAME = "fast"
   GRANULARITY_GB = 1
   """,
   tests=[dict(fn="slurm_bb_pools", args=[], rc="OK", ret='{"pools":[{"id":"fast","quantity":200,"granularity":1}]}', popen={"df -Pk /fast": "209715200\n"}),
          dict(fn="slurm_bb_pools", args=[], rc="OK", ret='"quantity":0')],
   caveats=BBN)

BB("bb-status-report", "Answer scontrol show bbstat with usage per job", "burst-buffer",
   """Implement the status hook so that 'scontrol show bbstat' prints the size of each job's
   directory on the fast tier. A quick way to see who is using the space.""",
   funcs={
       "slurm_bb_get_status": """
       local out = sh(string.format("du -sm %s/* | sort -rn | head -n %d", ROOT, MAX_ROWS))
       if out == "" then return slurm.SUCCESS, "No burst buffer directories in use.\\n" end
       return slurm.SUCCESS, "MB\\tDirectory\\n" .. out .. "\\n\"""",
   },
   cfg="""
   ROOT = "/fast/bb"
   MAX_ROWS = 20
   """,
   tests=[dict(fn="slurm_bb_get_status", args=["1000", "1000"], rc="OK", ret="5120\t/fast/bb/55", popen={"du -sm /fast/bb/*": "5120\t/fast/bb/55\n"}),
          dict(fn="slurm_bb_get_status", args=["1000", "1000"], rc="OK", ret="No burst buffer directories")],
   caveats=BBN)

BB("bb-log-all-stages", "Log every burst buffer stage with its arguments", "burst-buffer",
   """A skeleton burst_buffer.lua that implements every required function, logs each call with its
   arguments and returns success. The starting point for writing or debugging your own.""",
   funcs={name: 'slurm.log_info("%s: %s", "' + name + '", table.concat({ ' + ", ".join("tostring(%s)" % a for a in sig.replace("...", "").split(", ") if a and a not in ("job_info",)) + ' }, " "))\nreturn slurm.SUCCESS' + (', \'{"pools":[{"id":"test","quantity":100,"granularity":1}]}\'' if name == "slurm_bb_pools" else (', "ok\\n"' if name == "slurm_bb_get_status" else ""))
          for name, sig in {
              "slurm_bb_job_process": "job_script, uid, gid", "slurm_bb_pools": "", "slurm_bb_job_teardown": "job_id, job_script, hurry, uid, gid",
              "slurm_bb_setup": "job_id, uid, gid, pool, bb_size, job_script", "slurm_bb_data_in": "job_id, job_script, uid, gid",
              "slurm_bb_test_data_in": "job_id, job_script, uid, gid", "slurm_bb_real_size": "job_id, uid, gid",
              "slurm_bb_paths": "job_id, job_script, path_file, uid, gid", "slurm_bb_pre_run": "job_id, job_script, uid, gid",
              "slurm_bb_post_run": "job_id, job_script, uid, gid", "slurm_bb_data_out": "job_id, job_script, uid, gid",
              "slurm_bb_test_data_out": "job_id, job_script, uid, gid", "slurm_bb_get_status": "uid, gid"}.items()},
   tests=[dict(fn="slurm_bb_setup", args=["55", "1000", "1000", "test", "10", "/tmp/s", JI], rc="OK", msg="slurm_bb_setup: 55 1000 1000 test 10 /tmp/s"),
          dict(fn="slurm_bb_pools", args=[], rc="OK", ret='"pools"'), dict(fn="slurm_bb_pre_run", args=["55", "/tmp/s", "1000", "1000", JI], rc="OK", msg="slurm_bb_pre_run: 55 /tmp/s 1000 1000")],
   caveats=BBN)
