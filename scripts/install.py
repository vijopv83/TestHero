"""Install skill files locally, never install dependencies or invoke an agent."""
import argparse, shutil, tempfile, datetime, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def install(dest,upgrade=False):
    dest=Path(dest).expanduser().absolute()
    if dest.is_symlink(): raise ValueError('Refusing symlink destination')
    if dest.resolve()==ROOT or ROOT in dest.resolve().parents:raise ValueError('Choose an installation directory outside the source')
    if dest.exists() and not upgrade:raise ValueError('Existing install; use --upgrade to back it up first')
    if dest.exists() and any(dest.rglob('*.sqlite3')):raise ValueError('Move legacy project databases and evidence to private workspace first; no files changed')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.testhero-install-') as tmp:
        staged=Path(tmp)/'testhero'
        ignore_common=shutil.ignore_patterns('__pycache__','.venv','.testhero','.testhero-private','*.sqlite*','*.db','.env','evidence','runs','.git')
        def ignore(directory,names):
            excluded=set(ignore_common(directory,names))
            if Path(directory).resolve()!=ROOT/'starter'/'qa': excluded.add('data')
            return excluded
        shutil.copytree(ROOT,staged,ignore=ignore)
        backup=None
        if dest.exists():
            backup_root=dest.parent.parent/'testhero-backups';backup_root.mkdir(mode=0o700,exist_ok=True);backup=backup_root/(dest.name+'-backup-'+datetime.datetime.now().strftime('%Y%m%d%H%M%S%f'));dest.rename(backup)
        try:staged.rename(dest)
        except OSError:
            if backup:backup.rename(dest)
            raise
    return dest,backup
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--destination',default='~/.agents/skills/testhero');p.add_argument('--upgrade',action='store_true');a=p.parse_args()
    try:
        dest,backup=install(a.destination,a.upgrade);print('Installed:',dest);print('Backup:',backup or 'None');print('Install the declared runtime separately, then invoke $testhero in Codex.')
    except (ValueError,OSError) as e:p.error(str(e))
