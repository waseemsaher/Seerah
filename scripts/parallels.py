"""Locate parallel passages. A hit is not an attribution or a grading."""
from collections import defaultdict
import re, csv
from read import ROOT, pages, lectures, verses, seconds

def tokens(text):
    text = re.sub(r'[ً-ٰٟۖ-ۭـ]', '',text)
    text = text.translate(str.maketrans('إأآٱىة','اااايه')).replace('ﷺ',' صلى الله عليه وسلم ')
    return re.findall('[ء-ي]+',text)

def scan():
    data={}
    idx=defaultdict(list)
    for file,s,rows in lectures():
        seq=[(w,t) for t,line in rows for w in tokens(line)]
        words=[w for w,t in seq]
        n=int(file)-1
        data[n]=words,seq
        for i in range(len(words)-7):
            idx[tuple(words[i:i+8])].append((n,i))
    hits=defaultdict(list)
    for book in ['23833','1681','1727','1686','4445','1514','1673','43']:
        for (vol,page),lines in pages(book):
            line=' '.join(lines).split('الحواشي')[0]
            ws=tokens(line)
            for j in range(len(ws)-7):
                items=idx.get(tuple(ws[j:j+8]))
                if not items or len(items)>20: continue
                for n,i in items:
                    words,seq=data[n]
                    if i and j and words[i-1]==ws[j-1]: continue
                    size=8
                    while i+size<len(words) and j+size<len(ws) and words[i+size]==ws[j+size]:
                        size+=1
                    if len(set(ws[j:j+size])-set('صلي الله عليه وسلم رسول النبي رضي عنه قال عن ان و اله الا'.split()))<5:continue
                    hits[n,book].append((size,i,vol,page))
        print(book,flush=True)
    with (ROOT/'reviews/parallels.csv').open('w',encoding='utf-8-sig') as f:
        out=csv.writer(f)
        out.writerow(['المجلس','المصدر','الجزء','علامة الصفحة','البداية','آخر سطر','كلمات','مفتاح البحث المبسط'])
        for (n,book),matches in sorted(hits.items()):
            if not n:continue
            used=set()
            count=0
            words,seq=data[n]
            for size,i,v,p in sorted(matches,key=lambda a:(-a[0],a[1:])):
                if any(k in used for k in range(i,i+size)):continue
                used.update(range(i,i+size))
                count+=1
                if count>8: break
                out.writerow([n,book,v,p,seq[i][1],seq[i+size-1][1],size,' '.join(words[i:i+min(size,15)])])
if __name__=='__main__':scan()
