"""Verified local SQLite snapshots and non-overwriting restores."""
import argparse,contextlib,hashlib,json,os,shutil,sqlite3,sys,tempfile,time
from pathlib import Path
__version__='0.1.0rc2'
MAX=2*1024**3

def regular(p):
    p=Path(p)
    if p.is_symlink() or not p.is_file():raise ValueError('Regular file required')
    if p.stat().st_size>MAX:raise ValueError('File limit exceeded')
    return p
def digest(p):
    h=hashlib.sha256();n=0
    with regular(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            n+=len(b)
            if n>MAX:raise ValueError('File limit exceeded')
            h.update(b)
    return {'bytes':n,'sha256':h.hexdigest()}
def integrity(p,deadline):
    with contextlib.closing(sqlite3.connect(regular(p).resolve().as_uri()+'?mode=ro',uri=True,timeout=2)) as c:
        c.set_progress_handler(lambda:int(time.monotonic()>deadline),10000)
        if c.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:raise ValueError('Integrity check failed')
def sync(p):
    with p.open('r+b') as f:f.flush();os.fsync(f.fileno())
def unique_fields(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate JSON field')
        result[key]=value
    return result

def verify(directory):
    d=Path(directory)
    if d.is_symlink() or not d.is_dir():raise ValueError('Invalid snapshot directory')
    with regular(d/'manifest.json').open('rb') as f:raw=f.read(4097)
    if len(raw)>4096:raise ValueError('Manifest too large')
    m=json.loads(raw,object_pairs_hook=unique_fields);p=d/'database.sqlite3'
    if not isinstance(m,dict) or set(m)!={'format','file','integrity'} or type(m['format']) is not int or m['format']!=1 or m['integrity']!='ok' or not isinstance(m['file'],dict) or type(m['file'].get('bytes')) is not int or m['file']!=digest(p):raise ValueError('Snapshot manifest/digest mismatch')
    if any((d/('database.sqlite3'+suffix)).exists() or (d/('database.sqlite3'+suffix)).is_symlink() for suffix in ('-wal','-shm','-journal')):raise ValueError('Snapshot has sidecars')
    integrity(p,time.monotonic()+60);return m
def backup(source,directory):
    src=regular(source);out=Path(directory)
    if out.exists() or out.is_symlink():raise FileExistsError('Destination exists')
    deadline=time.monotonic()+60
    with tempfile.TemporaryDirectory(dir=out.parent) as t:
        d=Path(t);p=d/'database.sqlite3'
        def progress(status,remaining,total):
            if time.monotonic()>deadline or total*page_size>MAX:raise TimeoutError('Backup time/size limit')
        with contextlib.closing(sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True,timeout=2)) as a,contextlib.closing(sqlite3.connect(p,timeout=2)) as b:
            a.execute('PRAGMA query_only=ON');page_size=a.execute('PRAGMA page_size').fetchone()[0]
            if a.execute('PRAGMA page_count').fetchone()[0]*page_size>MAX:raise ValueError('Database exceeds limit')
            a.backup(b,pages=256,progress=progress,sleep=.05);b.execute('PRAGMA journal_mode=DELETE')
        integrity(p,deadline);sync(p);m={'format':1,'file':digest(p),'integrity':'ok'}
        f=d/'manifest.json';f.write_text(json.dumps(m,sort_keys=True),encoding='utf8');sync(f)
        out.mkdir() # exclusive reservation; manifest is published last
        try:os.link(p,out/p.name);os.link(f,out/f.name)
        except BaseException:
            for n in ('database.sqlite3','manifest.json'):(out/n).unlink(missing_ok=True)
            out.rmdir();raise
    return m
def restore(directory,destination):
    out=Path(destination)
    if any(p.exists() or p.is_symlink() for p in [out]+[out.with_name(out.name+s) for s in ('-wal','-shm','-journal')]):raise FileExistsError('Destination or sidecar exists')
    m=verify(directory);src=Path(directory)/'database.sqlite3'
    with tempfile.TemporaryDirectory(dir=out.parent) as t:
        p=Path(t)/'restore.db';shutil.copyfile(src,p)
        if digest(p)!=m['file']:raise ValueError('Copy mismatch')
        integrity(p,time.monotonic()+60);sync(p);os.link(p,out)
    return m
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--version',action='version',version=__version__);s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('backup');a.add_argument('source',type=Path);a.add_argument('destination',type=Path);a=s.add_parser('restore');a.add_argument('snapshot',type=Path);a.add_argument('destination',type=Path);a=s.add_parser('verify');a.add_argument('snapshot',type=Path);v=p.parse_args()
    try:
        r=backup(v.source,v.destination) if v.action=='backup' else restore(v.snapshot,v.destination) if v.action=='restore' else verify(v.snapshot);print(json.dumps(r,indent=2));return 0
    except (ValueError,OSError,sqlite3.Error,TypeError,RecursionError) as e:print(f'ERROR: {e}',file=sys.stderr);return 2
