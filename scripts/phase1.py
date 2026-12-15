"""Assemble the working edition. Source matches never modify the draft."""
import csv
import json
import re
from collections import defaultdict
from hashlib import sha256
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from read import ROOT, lectures, seconds, path, sources, pages
from parallels import tokens
from edition import PENDING, edit

REV = ROOT/'reviews'


def witnesses():
    result = []
    lookup = defaultdict(list)
    for line in (ROOT/'scripts/witnesses.tsv').read_text().splitlines():
        if '\t' not in line:
            book = line
            is_b = book == 'البخاري'
            source = path('1681' if is_b else '1727').read_text()
            # Stop at a new heading even if the next report lacks a number.
            marks = list(re.finditer(r'^◆ (?!\[ص)(.*)$|^\((\d+)\)', source, re.M))
            lookup.clear()
            for j,m in enumerate(marks):
                number = re.match(r'(\d+)\s*-',m[1] or '') if is_b else m
                if not number:
                    continue
                ident = number[1 if is_b else 2]
                if ident:
                    end = marks[j+1].start() if j+1<len(marks) else len(source)
                    lookup[ident].append(source[m.end():end])
            continue
        number, lessons, key = line.split('\t')
        phrase = ' '.join(tokens(key))
        if not any(' '+phrase+' ' in ' '+' '.join(tokens(t))+' ' for t in lookup[number]):
            raise ValueError((book,number,key))
        result.append((book,number,lessons,key))
    return result


def hadith_text(items):
    rows = ['# شواهد من الصحيحين','',
            'تحقّق البرنامج من وجود كل مفتاح في موضع الرقم في النسخة المرفقة بعد تقريب الرسم وإزالة التشكيل. يقتصر التحقق على العبارة، وقد تتعدد طرق مسلم تحت رقم واحد. لا تُستعمل المفاتيح للاقتباس الحرفي ولا للحكم على الأسانيد. بعض الإحالات للمقارنة مع الدرس ولا تعني تصريح الشيخ بالعزو.', '',
            'في المجلس 31 جرى تصحيح الإحالة إلى البخاري 3905. يظهر عنوان باب الجوار بين 2298 والخبر التالي في الملف، فلا يصح حمل الخبر على آخر رقم ظهر قبله. وفي المجلس 3 ينبغي التمييز بين متني البراق وشق الصدر تحت مسلم 162.', '',
            '| الكتاب | الرقم | عبارة البحث | المجالس |','|---|---|---|---|']
    for book,num,lessons,key in items:
        links = '، '.join(f'[{n}]({int(n):02}.md)' for n in lessons.split())
        rows.append(f'| {book} | {num} | {key} | {links} |')
    return '\n'.join(rows)+'\n'


def verify_parallels():
    """Verify full two-sided spans, not just the truncated CSV search key."""
    raw = {}
    for i,_,rows in lectures():
        seq = [(w,t) for t,l in rows for w in tokens(l)]
        starts = defaultdict(list)
        for j,(_,t) in enumerate(seq):
            starts[t].append(j)
        raw[int(i)-1] = seq, starts
    requests = defaultdict(list)
    with (REV/'parallels.csv').open(encoding='utf-8-sig') as f:
        for id_,row in enumerate(list(csv.reader(f))[1:],1):
            n,k,v,p,t,u,length,key = row
            seq,starts = raw[int(n)]
            spans = set()
            for start in starts[t]:
                part = seq[start:start+int(length)]
                if len(part)==int(length) and part[-1][1]==u and ' '.join(w for w,_ in part[:15])==key:
                    spans.add(' '.join(w for w,_ in part))
            requests[k,int(v),int(p)].append((id_,spans))
    found = set()
    for k in sorted({key[0] for key in requests}):
        for (v,p),lines in pages(k):
            if (k,v,p) not in requests:
                continue
            text = ' '+' '.join(tokens(' '.join(lines).split('الحواشي')[0]))+' '
            for id_,spans in requests[k,v,p]:
                if any(' '+s+' ' in text for s in spans):
                    found.add(id_)
    count = sum(map(len,requests.values()))
    if len(found)!=count:
        raise ValueError(('Unmatched rows',set(range(1,count+1))-found))
    return count


def assemble():
    items = witnesses()
    files = {'reviews/hadith.md':hadith_text(items)}
    manifest = []
    with ZipFile(REV/'transcripts-draft.zip') as z, ZipFile(REV/'ayah-companion.zip') as a:
        for i,src,rows in lectures():
            n = int(i)-1
            if not n:
                continue
            label = f'{n:02}.md'
            url = re.search(r'https?://\S+',src)[0]
            draft = z.read(label).decode()
            lines = re.findall(r'^\*\*\[([0-9:]+)\]\*\* *(.*)$',draft,re.M)
            if [t for t,l in lines]!=[t for t,l in rows]:
                raise ValueError(n)
            files['draft/'+label] = draft
            files['reviews/'+label] = (REV/label).read_text()
            files['verses/'+label] = a.read(label).decode()
            changes = []
            for j,((t,before),(_,after)) in enumerate(zip(rows,lines),1):
                expected,why = edit(n,t,before)
                if after!=expected:
                    raise ValueError((n,t))
                if before!=after or (n,t) in PENDING:
                    changes.append(dict(row=j,time=t,original=before,reading=after,
                        status='proposed' if before!=after else 'deferred',
                        note=why or PENDING[n,t],url=f'{url}&t={max(0,seconds(t)-5)}s'))
            manifest.append(dict(lesson=n,title=src.splitlines()[0].lstrip('# '),video=url,
                audio_checked=False,rows=len(rows),draft='draft/'+label,review='reviews/'+label,
                verses='verses/'+label,changes=changes))
        for name in ('ayah-index.md','ayah-differences.md'):
            files['verses/'+name] = a.read(name).decode()
    files['manifest.json'] = json.dumps(manifest,ensure_ascii=False,indent=2)+'\n'
    for name in ['CHANGES.md','pending.md','listening.md','ansar.md','quotation-decisions.md',
                 'parallels.csv','verse-candidates.csv','ayah-differences.md','ayah-index.md','deferred.md']:
        files['reviews/'+name]=(REV/name).read_text(encoding='utf-8')
    for name in ['PROGRESS.md','DECISIONS.md','SOURCES.json','scripts/quotations.tsv']:
        files[name]=(ROOT/name).read_text()
    index=['# السيرة النبوية · نسخة العمل الأولى','',
           'ابدأ بالتسجيل، ثم افتح مراجعة المجلس. يعرض التفريغ قراءة مقترحة مع بقاء التوقيت. تحتوي المقارنة على آيات مرشحة وقد تتعدد للموضع نفسه. لم يُراجع الصوت. لا تُنسب الصياغة المقترحة للشيخ على أنها نقله الحرفي.','',
           '[سجل التحرير](reviews/CHANGES.md) · [شواهد الصحيحين](reviews/hadith.md) · [المؤجل](reviews/deferred.md) · [الأنصار](reviews/ansar.md)','',
           '| المجلس | التسجيل | المادة | عدد السطور | المعدّل |','|---|---|---|---:|---:|']
    for d in manifest:
        title=d['title'].split('|')
        name=title[1].strip() if len(title)>1 else title[0]
        count=sum(c['status']=='proposed' for c in d['changes'])
        index.append(f"| {d['lesson']} | [{name}]({d['video']}) | [المراجعة]({d['review']}) · [التفريغ]({d['draft']}) · [الآيات]({d['verses']}) | {d['rows']} | {count} |")
    files['README.md']='\n'.join(index)+'\n'
    return files


if __name__=='__main__':
    for k,meta in sources.items():
        if sha256(path(k).read_bytes()).hexdigest()!=meta['sha256']:
            raise ValueError(k)
    print('Verified matches',verify_parallels())
    files=assemble()
    (REV/'hadith.md').write_text(files['reviews/hadith.md'])
    with ZipFile(REV/'phase1.zip','w') as z:
        for name,body in sorted(files.items()):
            z.writestr(ZipInfo(name),body.encode(),compress_type=ZIP_DEFLATED,compresslevel=9)
