#!/usr/bin/env python3
"""Launch frame scripts with the existing shared numerical runtime; install nothing."""
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    executable = Path('/opt/homebrew/bin/python3.13')
    runtime = root / '.runtime'
    if not executable.is_file() or not runtime.is_dir():
        raise SystemExit('Existing frame Python/runtime is missing; do not create a replacement environment.')
    env = os.environ.copy()
    env['PYTHONPATH'] = str(runtime) + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    args = sys.argv[1:]
    if args == ['--check']:
        probe = ('import json,sys,numpy,shapely,manifold3d; '
                 'print(json.dumps(dict(python=sys.executable,numpy=numpy.__version__,'
                 'numpy_file=numpy.__file__,shapely=shapely.__version__,'
                 'manifold_file=manifold3d.__file__),indent=2))')
        raise SystemExit(subprocess.run([str(executable), '-B', '-c', probe], env=env).returncode)
    if not args or args[0].startswith('-'):
        raise SystemExit('Usage: python3 source/frame_factory_python.py SCRIPT.py [args], or --check')
    script = Path(args[0]).resolve()
    if not script.is_file() or script.suffix != '.py':
        raise SystemExit('Expected an existing Python script.')
    os.execve(str(executable), [str(executable), '-B', str(script), *args[1:]], env)


if __name__ == '__main__':
    main()
