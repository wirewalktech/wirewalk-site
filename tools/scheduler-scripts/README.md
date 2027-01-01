# Scheduler script libraries

Source of truth for `/slurm-lua/` (and the PBS and LSF libraries). The pages under
`_slurm_lua/`, `slurm-lua/` and `assets/slurm-lua/` are generated; edit the specs here instead.

- `specs/*.py` : one entry per script (title, summary, settings, Lua body, test cases).
- `gen.py` : builds each standalone script and runs every test case under Lua 5.1 and 5.4 (`pip install lupa`).
- `mock.lua` : mock of the Slurm Lua interface. It only accepts names listed in `api.json`.
- `api.json` : field, option, constant and errno names extracted from Slurm source (tag slurm-26-11-2-1).
- `site.py` : runs the tests, then writes the Jekyll pages, raw script files and the tarball.

```sh
python3 tools/scheduler-scripts/gen.py                 # tests only
python3 tools/scheduler-scripts/site.py .              # tests, then regenerate pages
```

Evidence label: Verified means "passes the mock harness". Nothing here has been run on a live slurmctld.
