"""Operator-confirmed, quiescent local backup/restore. No secrets or external session files."""
import hashlib,json,os,sqlite3,shutil
from contextlib import closing
from pathlib import Path
import core
DIRS=('evidence','reports','ui-baselines')
LIMIT=2_000_000_000

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def regular(p):
    if p.is_symlink() or not p.is_file():raise ValueError('Only regular non-symlink files allowed')
def copy(src,dst):
    regular(src);dst.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with src.open('rb') as a,os.fdopen(os.open(dst,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as b:shutil.copyfileobj(a,b)
def manifest(root):
    rows=[];size=0
    for f in sorted(root.rglob('*')):
        if f.is_symlink():raise ValueError('Symlink in backup')
        if f.is_dir():continue
        regular(f);rel=f.relative_to(root).as_posix()
        if rel=='manifest.json':continue
        if rel!='workbench.sqlite3' and rel.split('/')[0] not in DIRS:raise ValueError('Unexpected backup path')
        size+=f.stat().st_size
        if size>LIMIT:raise ValueError('Backup size limit exceeded')
        rows.append({'path':rel,'bytes':f.stat().st_size,'sha256':sha(f)})
    return rows

def integrity(db):
    regular(db)
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
        if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('SQLite integrity failure')
        if not {'projects','runs','history','discoveries'}<=set(x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")):raise ValueError('Not a TestHero database')
def backup(out,confirm=False):
    if confirm is not True:raise ValueError('Confirm every Workbench/runner process is stopped and no database/artifact writers remain')
    regular(core.DB);dest=Path(out).absolute();parent=dest.parent
    if dest.exists() or dest.is_symlink() or dest.is_relative_to(core.DB.parent):raise ValueError('Choose new backup folder outside active private workspace')
    parent.mkdir(mode=0o700,parents=True,exist_ok=True);dest.mkdir(mode=0o700)
    try:
        with closing(sqlite3.connect(core.DB.resolve().as_uri()+'?mode=ro',uri=True)) as src:
            if any(src.execute(f"SELECT 1 FROM {t} WHERE status='running'").fetchone() for t in ('runs','discoveries')):raise ValueError('Recover or complete active jobs before backup')
            if src.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='obs_sessions'").fetchone() and src.execute("SELECT 1 FROM obs_sessions WHERE status='running'").fetchone():raise ValueError("Finish or explicitly recover active observation before backup")
            if src.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='explore_runs'").fetchone() and src.execute("SELECT 1 FROM explore_runs WHERE status='running'").fetchone():raise ValueError("Finish or explicitly recover active exploration before backup")
            fd=os.open(dest/'workbench.sqlite3',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
            with closing(sqlite3.connect(dest/'workbench.sqlite3')) as target:src.backup(target)
        size=(dest/'workbench.sqlite3').stat().st_size
        if size>LIMIT:raise ValueError('Backup size limit exceeded')
        for name in DIRS:
            root=core.DB.parent/name
            if not root.exists() and not root.is_symlink():continue
            if root.is_symlink() or not root.is_dir():raise ValueError('Invalid artifact directory')
            for f in root.rglob('*'):
                if f.is_symlink():raise ValueError('Symlink artifact')
                if f.is_dir():continue
                regular(f);size+=f.stat().st_size
                if size>LIMIT:raise ValueError('Backup size limit exceeded')
                copy(f,dest/name/f.relative_to(root))
        integrity(dest/'workbench.sqlite3');rows=manifest(dest)
        with os.fdopen(os.open(dest/'manifest.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:json.dump({'format':1,'files':rows,'note':'Private; excludes external credentials/session files. Operator must keep all writers stopped.'},f,indent=2)
        return {'backup':str(dest),'files':len(rows),'bytes':sum(v['bytes'] for v in rows)}
    except Exception:shutil.rmtree(dest);raise

def restore(source,out,confirm=False):
    if confirm is not True:raise ValueError('Confirm private backup source and restore into new workspace')
    root=Path(source).absolute();dest=Path(out).absolute()
    if not root.is_dir() or root.is_symlink() or dest.exists() or dest.is_symlink() or dest.is_relative_to(root) or dest.is_relative_to(core.DB.parent):raise ValueError('Use existing trusted backup and new independent destination')
    regular(root/'manifest.json');m=json.loads((root/'manifest.json').read_text());rows=manifest(root)
    if m.get('format')!=1 or rows!=m.get('files'):raise ValueError('Backup inventory/checksum mismatch')
    integrity(root/'workbench.sqlite3');dest.mkdir(mode=0o700,parents=True)
    try:
        for r in rows:copy(root/r['path'],dest/r['path'])
        if manifest(dest)!=rows:raise ValueError('Restored inventory mismatch')
        integrity(dest/'workbench.sqlite3')
        return {'database':str(dest/'workbench.sqlite3'),'files':len(rows),'status':'RESTORED','note':'Set TESTHERO_DB explicitly; re-provision external credentials, sessions and local runtimes. Verify environment before executing.'}
    except Exception:shutil.rmtree(dest);raise
