"""Locate exact runs of at least six normalized tokens. No quotation attribution."""
import csv,re
from collections import defaultdict
from read import ROOT,lectures,verses,seconds

def words(s):
    s=s.replace('ءَا','آ').replace('هُۥ','ه').replace('هِۦ','ه').replace('نَٰه','ناه').replace('يَٰت','يات')
    s=re.sub('[\u064b-\u065f\u0670\u06d6-\u06edـ]','',s)
    return re.findall('[ء-ي]+',s.translate(str.maketrans('أإآٱىة','اااايه')))

index=defaultdict(list)
for pos,line in verses():
    seq=words(line)
    for j in range(len(seq)-5):
        index[tuple(seq[j:j+6])].append((pos,seq,j))

with (ROOT/'reviews/verse-candidates.csv').open('w',encoding='utf-8-sig') as f:
    out=csv.writer(f)
    out.writerow(['الملف','بداية السطر','آخر سطر','السورة','الآية','عدد الكلمات','عبارة البحث بعد التطبيع','التسجيل'])
    for file,s,rows in lectures():
        url=re.search(r'https?://\S+',s)[0]
        tokens=[(w,t) for t,line in rows for w in words(line)]
        seq=[w for w,t in tokens]
        for i in range(len(seq)-5):
            for (surah,ayah),v,j in index.get(tuple(seq[i:i+6]),[]):
                if i and j and seq[i-1]==v[j-1]: continue
                n=6
                while i+n<len(seq) and j+n<len(v) and seq[i+n]==v[j+n]: n+=1
                out.writerow([file,tokens[i][1],tokens[i+n-1][1],surah,ayah,n,' '.join(seq[i:i+n]),url+'&t='+str(seconds(tokens[i][1]))+'s'])
