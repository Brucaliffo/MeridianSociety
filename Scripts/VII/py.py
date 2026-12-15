import sys,subprocess
# Phase VII runner: same as Scripts/VI/py.py (prepends ARGS and the V/VI helpers)
sys.exit(subprocess.call([sys.executable,'Scripts/VI/py.py',*sys.argv[1:]]))
