import json, re, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sources = json.loads((ROOT / 'SOURCES.json').read_text())
def path(key):
    import hashlib
    meta = sources[key]
    target = ROOT / meta['path']
    archive = ROOT / 'sources' / 'packed' / (key + '.zip')
    if not target.exists() and archive.exists():
        with zipfile.ZipFile(archive) as z:
            data = z.read(meta['path'])
        if hashlib.sha256(data).hexdigest() != meta['sha256']:
            raise ValueError('Checksum mismatch: ' + key)
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    return target

def seconds(t):
    parts = [int(p) for p in t.split(':')]
    if len(parts) not in (2,3) or any(not 0 <= p < 60 for p in parts[1:]):
        raise ValueError(t)
    return sum(n * 60**i for i,n in enumerate(reversed(parts)))

def lectures():
    with zipfile.ZipFile(path('lectures')) as z:
        for name in sorted(z.namelist()):
            if name.endswith('.md'):
                s = z.read(name).decode('utf-8-sig')
                rows = re.findall(r'^\*\*\[([0-9:]+)\]\*\* *(.*)$',s,re.M)
                yield Path(name).name.split()[0],s,rows

def pages(key):
    vol = 0
    with path(key).open() as f:
        current = None
        for line in f:
            line = line.strip()
            if key=='23833' and re.fullmatch(r'الجزء [12]',line):
                vol = int(line[-1])
                continue
            m = re.fullmatch(r'── (?:الجزء (\d+) · )?صفحة (\d+) ──',line)
            if m:
                if current: yield current,body
                current = int(m[1] or vol), int(m[2])
                body = []
            elif current and line and '══' not in line:
                body.append(line)
        if current: yield current,body

def verses():
    sura = 0
    for line in path('quran').read_text().splitlines():
        if line.startswith('سورة '):
            sura += 1
            number = 0
        elif m := re.search(r'﴿(\d+)﴾$',line):
            number += 1
            if int(m[1]) != number: raise ValueError(line)
            yield (sura,number),line

def extract(mode,key,*args):
    if mode == 'lecture':
        start,end = map(seconds,args)
        for i,s,rows in lectures():
            if i==key.zfill(2):
                return '\n'.join(f'[{t}] {line}' for t,line in rows if start<=seconds(t)<end)
    elif mode == 'page':
        target = tuple(map(int,args))
        return '\n---\n'.join('\n'.join(body) for pos,body in pages(key) if pos==target)
    elif mode == 'ayah':
        return dict(verses()).get((int(key),int(args[0])),'')
    return ''

if __name__=='__main__':
    print(extract(*sys.argv[1:]) or sys.exit('لم يُعثر على النص المطلوب'))
