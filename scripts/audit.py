import hashlib, json, re
from collections import Counter
from read import ROOT, sources, path, lectures, seconds, verses, pages

report = {'sources':{},'files':[]}
for key,meta in sources.items():
    data = path(key).read_bytes()
    if len(data)!=meta['bytes'] or hashlib.sha256(data).hexdigest()!=meta['sha256']:
        raise ValueError(key)
    info = report['sources'][key] = {'sha256_ok':True}
    if key not in ('lectures','quran'):
        labels = Counter(pos for pos,body in pages(key))
        counts = Counter(v for (v,p) in labels.elements())
        info["repeated_labels"] = sum(n>1 for n in labels.values())
        info.update(markers_by_volume=dict(counts), replacement_chars=data.decode().count('�'))
counts = Counter(s for (s,n),line in verses())
if len(counts)!=114 or sum(counts.values())!=6236: raise ValueError('Quran numbering')
report['verses_by_sura'] = list(counts.values())
for i,s,rows in lectures():
    times = [seconds(t) for t,_ in rows]
    report['files'].append(dict(file=i,title=s.splitlines()[0].strip('# '),
        url=re.search(r'https?://\S+',s)[0], cues=len(rows),
        first=rows[0][0],last=rows[-1][0],
        reversals=[rows[j][0] for j in range(1,len(times)) if times[j]<times[j-1]],
        gaps_over_30s=[rows[j-1][0] for j in range(1,len(times)) if times[j]-times[j-1]>30],
        unparsed=s.count('**[')-len(rows),replacement_chars=s.count('�')))
(ROOT/'reviews/audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
