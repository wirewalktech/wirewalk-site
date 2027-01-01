# Scheduler script libraries

Source for `/slurm-lua/`, `/pbs-hooks/` and `/lsf-scripts/`. Edit the specs here, then rebuild the pages.

- `specs/*.py` : one entry per Slurm script (title, summary, settings, Lua body, cases).
- `gen.py`, `mock.lua`, `api.json` : build each standalone script and run its cases under Lua 5.1 and 5.4 (`pip install lupa`).
- `pbs-lsf/` : the PBS and LSF libraries with their own specs, build and tests.
- `site.py`, `hubs.py` : write the Jekyll pages, raw script files and archives.

```sh
python3 tools/scheduler-scripts/gen.py
python3 tools/scheduler-scripts/pbs-lsf/tests/run_all.py
python3 tools/scheduler-scripts/site.py . --pbs tools/scheduler-scripts/pbs-lsf/pbs --lsf tools/scheduler-scripts/pbs-lsf/lsf
```
