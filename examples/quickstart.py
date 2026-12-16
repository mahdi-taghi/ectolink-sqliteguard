"""Fictional local example; creates and cleans its own temporary directory."""
import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def cli(root, tool, *args, expected=0):
    module = tool if tool == 'dataguard' else 'ectolink_' + tool
    cmd = [sys.executable, '-I', '-m', module, *map(str, args)]
    result = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding='utf-8', timeout=90)
    require(result.returncode == expected, f'{tool}: expected exit {expected}, got {result.returncode}: {result.stdout} {result.stderr}')
    return json.loads(result.stdout) if result.stdout.strip() else None

def put(root, name, text):
    p = root / name
    p.write_bytes(text.encode('utf-8'))
    return p

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def sqliteguard(root):
    with closing(sqlite3.connect(root/'live.db')) as c, c:
        c.execute('create table sales (region text, amount integer)')
        c.executemany('insert into sales values (?,?)',[('North',100),('South',80)])
    cli(root,'sqliteguard','backup','live.db','snapshot')
    cli(root,'sqliteguard','verify','snapshot')
    cli(root,'sqliteguard','restore','snapshot','restored.db')
    with closing(sqlite3.connect(root/'restored.db')) as c:
        total=c.execute('select sum(amount) from sales').fetchone()[0]
    require(total==180,'Restore contents mismatch')
    original=digest(root/'restored.db')
    cli(root,'sqliteguard','restore','snapshot','restored.db',expected=2)
    require(digest(root/'restored.db')==original,'Existing destination changed')
    return {'restored_total':total,'existing_destination_refused':True}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--development', action='store_true', help='Run against an installed development build rather than the pinned public release')
    a = p.parse_args()
    installed = version('ectolink-sqliteguard')
    if not a.development:
        require(installed == '0.1.0rc1', 'Install the exact release described in QUICKSTART.md')
    with tempfile.TemporaryDirectory(prefix='ectolink_example_') as temp:
        print(json.dumps({'version': installed, 'status': 'PASS', 'evidence': sqliteguard(Path(temp))}, indent=2))

if __name__ == '__main__':
    main()
