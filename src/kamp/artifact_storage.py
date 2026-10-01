"""Lossless split storage for large result files on the GitHub connector.

This changes storage only. Part hashes and the reconstructed complete SHA256
are checked before a consumer uses the original scientific file.
"""
from pathlib import Path
import hashlib
import json
import tempfile

PART_BYTES=3*1024*1024


def sha256(data):return hashlib.sha256(data).hexdigest()


def archive_file(path):
    path=Path(path);data=path.read_bytes();folder=Path(str(path)+'.parts')
    folder.mkdir(parents=True,exist_ok=True);parts=[]
    for i,start in enumerate(range(0,len(data),PART_BYTES)):
        b=data[start:start+PART_BYTES];name=f'part-{i:04d}.bin'
        (folder/name).write_bytes(b)
        parts.append(dict(name=name,bytes=len(b),sha256=sha256(b)))
    expected={p['name'] for p in parts}|{'manifest.json'}
    if any(p.name not in expected for p in folder.iterdir()):raise RuntimeError('unexpected storage part')
    manifest=dict(version=1,filename=path.name,bytes=len(data),sha256=sha256(data),part_bytes=PART_BYTES,parts=parts)
    (folder/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    return manifest


def restore_file(path,target=None):
    path=Path(path);folder=Path(str(path)+'.parts');manifest=folder/'manifest.json'
    if not manifest.exists():
        if target is not None:raise FileNotFoundError(manifest)
        if not path.exists():raise FileNotFoundError(path)
        return False
    m=json.loads(manifest.read_text())
    if m['version']!=1 or m['filename']!=path.name:raise RuntimeError('storage identity mismatch')
    digest=hashlib.sha256();total=0
    for part in m['parts']:
        name=part['name']
        if Path(name).name!=name:raise RuntimeError('invalid part path')
        b=(folder/name).read_bytes()
        if len(b)!=part['bytes'] or sha256(b)!=part['sha256']:raise RuntimeError('corrupt storage part')
        total+=len(b);digest.update(b)
    if total!=m['bytes'] or digest.hexdigest()!=m['sha256']:raise RuntimeError('complete storage hash mismatch')
    dest=Path(target) if target is not None else path
    if dest.exists():
        if dest.stat().st_size!=total or sha256(dest.read_bytes())!=m['sha256']:raise RuntimeError('existing scientific file differs from archive')
        return False
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent,prefix=dest.name+'.restore-',delete=False) as h:
        temp=Path(h.name)
        for part in m['parts']:h.write((folder/part['name']).read_bytes())
    if sha256(temp.read_bytes())!=m['sha256']:
        temp.unlink();raise RuntimeError('restored byte mismatch')
    temp.replace(dest)
    return True


def restore_all(root):
    count=0
    for manifest in sorted(Path(root).rglob('*.parts/manifest.json')):
        path=manifest.parent.with_name(manifest.parent.name[:-6])
        count+=int(restore_file(path))
    return count


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path,nargs='?',default=Path.cwd());a=p.parse_args()
    print('Restored files:',restore_all(a.root))
