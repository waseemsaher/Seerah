"""Anchor verse fragments to timed lecture cues. Never rewrite a transcript."""
from collections import defaultdict
import re, unicodedata
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from read import ROOT, lectures, verses, seconds, path

def norm(x):
    # For retrieval only. Never display this as the Quran.
    x=x.replace('ءَا','آ').replace('هُۥ','ه').replace('هِۦ','ه')
    x=x.replace('َٰ','ا').replace('ـٔ','ء')
    x=''.join(c for c in x if unicodedata.category(c).startswith('L') and c!='ـ')
    x=x.translate(str.maketrans('أإآٱىة','اااايه'))
    return x.replace('الصلوه','الصلاه').replace('الزكوه','الزكاه').replace('الحيوه','الحياه').replace('السموات','السماوات')

def words(line):
    for bit in line.split():
        w=norm(bit)
        if w:yield w,bit

def make_index():
    refs={}
    idx=defaultdict(list)
    for key,text in verses():
        seq=list(words(text))
        refs[key]=seq
        for j in range(len(seq)-2):
            idx[tuple(w for w,_ in seq[j:j+3])].append((key,j))
    return refs,idx

def scan(rows,refs,idx):
    seq=[(w,x,i) for i,(t,line) in enumerate(rows) for w,x in words(line)]
    a=[w for w,x,i in seq]
    groups=defaultdict(list)
    for i in range(len(a)-2):
        for key,j in idx.get(tuple(a[i:i+3]),()):
            b=refs[key]
            if i and j and a[i-1]==b[j-1][0]:continue
            size=3
            while i+size<len(a) and j+size<len(b) and a[i+size]==b[j+size][0]:
                size+=1
            groups[key].append((i,j,size))
    hits=[]
    for key,blocks in groups.items():
        for ix,(i,j,size) in enumerate(blocks):
            end=i+size
            last=j+size
            gaps=[]
            for p,q,length in blocks[ix+1:]:
                if p>end+3:break
                if p<end or q<last or q>last+3:continue
                if seconds(rows[seq[p][2]][0])-seconds(rows[seq[end-1][2]][0])>16:break
                gaps.append((' '.join(x for w,x,k in seq[end:p]),' '.join(x for w,x in refs[key][last:q])))
                size+=length
                end,last=p+length,q+length
            if size<6:continue
            firstrow,lastrow=seq[i][2],seq[end-1][2]
            if seconds(rows[lastrow][0])-seconds(rows[firstrow][0])>2*(end-i)+8:continue
            hits.append((i,end,key,size,firstrow,lastrow,gaps))
    # Suppress strictly shorter spans of the same verse at the same location.
    ends=defaultdict(int)
    for start,end,key,size,first,last,gaps in sorted(hits):
        if end<=ends[key]:continue
        ends[key]=end
        yield key,first,last,size,gaps

def all_hits():
    refs,idx=make_index()
    for i,s,rows in lectures():
        if int(i)==1:continue
        yield int(i)-1,s,rows,list(scan(rows,refs,idx))

def build():
    source = dict(verses())
    names = [l for l in path('quran').read_text().splitlines() if l.startswith('سورة ')]
    files = {}
    total = differences = 0
    counts = []
    table = ['# فروق داخل المقاطع المرشحة', '',
             'تخص المقارنة التفريغ الأصلي قبل التحرير. قد يشير الفراغ إلى تعليق أو تكرار أو آية مشابهة. تدل ∅ على غياب كلمة مقابلة في هذا الجزء فقط. يسبق الرابط بداية المقطع بخمس ثوانٍ حيث أمكن.', '',
             '| المجلس | بداية المقطع | السورة والآية | التفريغ الأصلي | المصحف |',
             '|---|---|---|---|---|']
    for n,s,rows,hits in all_hits():
        url = re.search(r'https?://\S+',s)[0]
        out = [s.splitlines()[0], '', 'مقارنة آلية مع التفريغ الأصلي. قد تتعدد الآيات للعبارة نفسها. يعرض كل مدخل الآية كاملة ولو اقتصر الاستشهاد على بعضها. أرقام الأسطر تحسب الأسطر المؤقتة فقط ابتداء من 1.', '']
        count = 0
        for (a,b),i,j,size,gaps in hits:
            time = rows[i][0]
            link = f'[{time}]({url}&t={max(0,seconds(time)-5)}s)'
            label = f'{names[a-1]} {b}'
            out += [f'## {label} · {link} · الأسطر {i+1}–{j+1}', '',
                    'المصحف', '', '> '+source[a,b], '', 'سياق التفريغ الآلي', '']
            out.extend(f'- {t} · {line}' for t,line in rows[i:j+1])
            out += ['', f'عدد الكلمات المتوافقة بعد توحيد الرسم للبحث فقط {size}.', '']
            if gaps:
                count += 1
                out += ['| التفريغ | المصحف |','|---|---|']
                for x,y in gaps:
                    pair = ' | '.join(z.replace('|','&#124;') or '∅' for z in (x,y))
                    table.append(f'| {n} | {link} | {label} | {pair} |')
                    out.append(f'| {pair} |')
                out.append('')
        if not hits:
            out.append('لم يظهر تطابق بالشروط المحددة.')
        files[f'{n:02}.md'] = '\n'.join(out)
        counts.append(f'| [{n}](./{n:02}.md) | {len(hits)} | {count} |')
        total += len(hits)
        differences += count
    index = f"""# مقابلة الاقتباسات القرآنية

[تنزيل ملفات المجالس مع الآيات والسياق](https://github.com/waseemsaher/Seerah/raw/refs/heads/main/reviews/ayah-companion.zip) · [جدول الفروق](ayah-differences.md)

فُحص التفريغ الأصلي للمجالس الخمسة والثلاثين. ظهر {total} ترشيحًا، منها {differences} فيها فرق داخلي واحد على الأقل. قد يتكرر الموضع لآيات متشابهة، وقد يكون الفرق من الرسم أو من الشرح. هذه الأعداد لا تحصي الأخطاء. لا تُجمع مع نتائج الفهرس السابق.

## أمثلة راجعنا سياقها

- المجلس 1 عند 10:10 يصرح بسورة يوسف. يوافق اللفظ يوسف 22. تظهر القصص 14 ضمن البدائل مع «وَٱسۡتَوَىٰٓ»، وإضافتها هنا تفسد الاقتباس.
- المجلسان 10 عند 02:02:30 و18 عند 48:01 يوردان «لا يحزنك». في الأنعام 33 «لَيَحۡزُنُكَ»، وتوافقها عبارة المجلس 13 عند 15:11. أُصلحت في الموضعين.
- المجلس 28 عند 01:26:46 يورد «ورقه الله يعلمها». أثبتنا «وَرَقَةٍ إِلَّا يَعۡلَمُهَا» من الأنعام 59، وتوقفنا عند حدود الاستشهاد.
- في المجالس 19 و20 و21 و23 ضُبطت سبعة مواضع من النحل 41. أبقينا تداخل «لا» والرد التالي في المجلس 19 عند 01:05:21–01:05:22 للسماع.

## حدود البحث

يبحث البرنامج عن ست كلمات فأكثر بعد تقريب الرسم وإهمال الحركات. يمكن أن تتوزع على مقاطع متتابعة من ثلاث كلمات فأكثر في الآية نفسها، بينها حتى ثلاث كلمات في كل نص. لا يفحص بهذه الطريقة طرفي الاقتباس ولا يستوعب الآيات القصيرة. لا يثبت التطابق أن المتكلم قصد التلاوة. تُنسخ الآية من المصحف المرفق دون تحويل. يعرض الجدول عدد الترشيحات في كل مجلس. تفتح الروابط على GitHub مراجعة المجلس، وفي الأرشيف تفتح ملف المقارنة.

| المجلس | الترشيحات | منها بفروق داخلية |
|---|---:|---:|
"""
    files['ayah-index.md'] = index + '\n'.join(counts)+'\n'
    files['ayah-differences.md'] = '\n'.join(table)+'\n'
    return files

if __name__=='__main__':
    files = build()
    with ZipFile(ROOT/'reviews/ayah-companion.zip','w') as z:
        for name,data in files.items():
            if name.startswith('ayah-'):
                (ROOT/'reviews'/name).write_text(data)
            z.writestr(ZipInfo(name),data.encode(),compress_type=ZIP_DEFLATED)
