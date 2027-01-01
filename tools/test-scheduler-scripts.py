#!/usr/bin/env python3
"""Run every scheduler-script test case. Exits non-zero on any failure."""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, os.path.join(here, "scheduler-scripts", "gen.py")]))
